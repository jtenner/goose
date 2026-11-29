"""Linux x86-64 AOT page and locality integration tests."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(command, *, expect=None, env=None):
    result = subprocess.run(command, text=True, capture_output=True, env=env, timeout=90)
    output = result.stdout + result.stderr
    if (result.returncode != 0 if expect is None else result.returncode == 0 or expect not in output):
        raise RuntimeError(f"{' '.join(map(str, command))}\n{output}")
    return result.stdout


def page_tests(exe, cc, root):
    directory = root / "pages"
    directory.mkdir()
    fixture = ROOT / "test" / "locality"
    shutil.copyfile(fixture / "page_lifecycle.src", directory / "main.goose")
    shutil.copyfile(fixture / "page_native.c", directory / "native.c")
    (directory / "main.build").write_text('c_sources = ["native.c"];\n')
    for options in (["-O0", "--debug"], ["-O2"]):
        executable = directory / "test"
        run([exe, "build", "--cc", cc, *options, "-o", executable, directory / "main.goose"])
        assert run([executable]) == "native page lifecycle ok\n"
    native = directory / "os-failures"
    run([cc, "-std=gnu11", "-O2", fixture / "page_os_failures.c", "-pthread", "-ldl", "-lm", "-o", native])
    run([native])
    for name, message in (("escape", "does not outlive the destination"),
                          ("wx", "requires a compile-time ReadOnly or ReadWrite"),
                          ("readonly", "cannot assign")):
        run([exe, "check", ROOT / "test" / "errors_tc" / f"native_page_{name}.goose"], expect=message)


def write_fixture(directory, page):
    shutil.copytree(ROOT / "samples" / "locality", directory)
    main = directory / "main.goose"
    text = main.read_text().replace("64, 4096, 16384", f"64, {page}, {4 * page}")
    for old, new in ((4096, page), (8192, 2 * page), (8272, 2 * page + 80)):
        text = text.replace(f"-1, {old});", f"-1, {new});")
    text = text.replace("fn main() {", 'extern fn snapshot_image(address: u64, bytes: u64);\n\nfn main() {')
    text = text.replace("assert(invoke_lane(unsafe_page_address(entry, 0), 2) == 15);",
                        f"""assert(invoke_lane(unsafe_page_address(entry, 0), 2) == 15);
        assert(!page_decommit(image, 0, 1));
        let missing, missing_ok = locality_entry(image, "lanes::not_placed");
        assert(!missing_ok);
        snapshot_image(unsafe_page_address(image, 0), {3 * page});""")
    text = text.replace('assert(unsafe_locality_base("lanes") % page_size() == 0);',
                        f'''assert(unsafe_locality_base("lanes") % page_size() == 0);
        snapshot_image(unsafe_locality_base("lanes"), {3 * page});''')
    text = text.replace('print("lane locality ok");', 'print(layout);')
    main.write_text(text)
    lanes = directory / "lanes.goose"
    lanes.write_text(lanes.read_text() + """
fn twin_a(value: u64) -> u64 { value ^ 3 }
fn twin_b(value: u64) -> u64 { value ^ 3 }
fn add_context(value: u64&, amount: u64) { value += amount; }
""")
    native = directory / "native.c"
    native.write_text(native.read_text() + """
#include <stdio.h>
#include <stdlib.h>
void snapshot_image(uint64_t address, uint64_t bytes) {
    const char *path = getenv("GOOSE_LOCALITY_TEST_SNAPSHOT");
    if (!path) return;
    FILE *file = fopen(path, "wb");
    if (!file || fwrite((const void *)(uintptr_t)address, 1, bytes, file) != bytes ||
        fclose(file)) abort();
}
""")
    return main


def add_unrelated(main):
    directory = main.parent
    source = directory / "unrelated.goose"
    lines = ["namespace unrelated;", "var private_state: u64 = 8;"]
    lines += [f"fn noise{i}<T>(x: T) -> T {{ x * {i + 2} }}" for i in range(96)]
    lines += ["thread_fn change() { lanes::add_context(private_state, 9); assert(private_state == 17); }",
              "fn run() {",
              "    assert(thread_wait(thread_spawn(change)));",
              "    assert(private_state == 8);",
              "    var value: u64 = 19;"]
    lines += [f"    value = noise{i}(value);" for i in range(96)]
    lines += ["    assert(value != 37);", "}"]
    source.write_text("\n".join(lines) + "\n")
    main.write_text("import .unrelated;\n" + main.read_text().replace("fn main() {",
                    "fn main() {\n    unrelated::run();"))
    lanes = directory / "lanes.goose"
    # Also change source line and specialization order within the group file.
    lanes.write_text(lanes.read_text().replace('locality("lanes");',
        'locality("lanes");\n\nlocality_member("") fn same_file_noise() -> u64 { 7 }\n'))


def compile_and_check(exe, cc, root, output, mode, options, page):
    binary = root / output
    snapshot = root / (output + ".mem")
    run([exe, "build", "--cc", cc, *options, f"--locality={mode}", "-o", binary, root / "main.goose"])
    group, = json.loads((root / (output + ".locality.json")).read_text())["groups"]
    actual = json.loads(run([binary], env={**os.environ, "GOOSE_LOCALITY_TEST_SNAPSHOT": str(snapshot)}))
    assert actual == {**group, "link_address": None}
    symbols = {m["name"]: m for m in group["members"]}
    assert "lanes::not_placed" not in symbols and "lanes::same_file_noise" not in symbols
    assert symbols["lanes::extract"]["entry_residue"] == 16
    assert symbols["lanes::count"]["offset"] == page
    assert symbols["lanes::separated"]["offset"] - symbols["lanes::calls"]["offset"] == 80
    assert "T=u64" in symbols["lanes::twice"]["signature"]
    assert symbols["lanes::twin_a"]["offset"] != symbols["lanes::twin_b"]["offset"]
    assert [s["permissions"] for s in group["sections"]] == ["rx", "r", "rw"]
    assert group["mapped_size"] == 3 * page
    assert group["mapped_size"] == group["payload_bytes"] + group["padding_bytes"] + group["page_rounding_bytes"]
    assert {i["symbol"] for i in group["imports"]} >= {"gs_idxfail", "native_bias"}
    assert any(r["external"] for r in group["relocations"])
    assert any(not r["external"] for r in group["relocations"])
    if "--debug" in options:
        assert any(not r["external"] and r["symbol"] == symbols["lanes::twice"]["symbol"]
                   for r in group["relocations"])
    assert group["reserved_slots"] == [{"offset": 128, "size": 32}]
    assert (group["link_address"] is None) == (mode == "mapped")
    raw = bytearray(snapshot.read_bytes())
    for r in group["relocations"]:
        start = r["offset"]
        raw[start:start + r["width"]] = bytes(r["width"])
    for m in symbols.values():
        if m["permissions"] not in ("rx", "r"):
            continue
        region = next(s for s in group["input_sections"] if s["offset"] == m["offset"])
        start = region["offset"]
        digest = hashlib.sha256(raw[start:start + region["size"]]).hexdigest()
        assert digest == region["sha256"], m["name"]
    return {**group, "link_address": None}


def locality_tests(exe, cc, root):
    page = os.sysconf("SC_PAGE_SIZE")
    baseline = root / "baseline"
    main = write_fixture(baseline, page)
    variant = root / "variant"
    alternate = write_fixture(variant, page)
    add_unrelated(alternate)
    for mode in ("static", "mapped"):
        for variant_options in (["-O2"], ["-O0", "--debug"]):
            original = compile_and_check(exe, cc, baseline, "program", mode, variant_options, page)
            noisy = compile_and_check(exe, cc, variant, "program", mode, variant_options, page)
            assert original == noisy, f"{cc} {mode} {variant_options} group layout changed outside the group"
    original = main.read_text()
    for old, new, expected in (
        (f"64, {page}, {4 * page}", f"64, {page}, 1", "padding budget exceeded"),
        (", 0, 8, 16, -1);", ", 0, 8, 17, -1);", "entry residue conflicts"),
        ("locality_slot(\"lanes\", 128, 32);", 'locality_slot("lanes", 0, 32);\n'
         'locality_place("lanes", "lanes::twin_a", 1, 1, -1, 17);', "fixed offset conflicts"),
        ('locality_import("lanes", "native_bias");', "", "undeclared native import: native_bias"),
        ('locality_import("lanes", "gs_idxfail");', "", "undeclared object dependency: gs_idxfail"),
    ):
        assert old in original
        main.write_text(original.replace(old, new))
        run([exe, "build", "--cc", cc, "-o", root / "rejected", main], expect=expected)
    main.write_text(original + "\nthread_fn bad() { lanes::calls += 1; }\n")
    run([exe, "check", main], expect="worker use of placed mutable data")
    main.write_text(original)
    lanes = main.parent / "lanes.goose"
    source = lanes.read_text()
    lanes.write_text(source.replace("calls += 1;", "calls += not_placed();"))
    run([exe, "check", main], expect="crosses lanes")
    lanes.write_text(source.replace("calls += 1;", "calls += unplaced;") + '\nlocality_member("") var unplaced: u64 = 1;\n')
    run([exe, "check", main], expect="global unplaced is outside lanes")
    plain = root / "plain.goose"
    plain.write_text('fn main() { print(6 * 7); }\n')
    executable = root / "plain"
    run([exe, "build", "--cc", cc, "-o", executable, plain])
    assert run([executable]) == "42\n"
    assert not (root / "plain.locality.json").exists()


def check_native_locality(exe, cc, base):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        return "requires Linux x86-64"
    base = Path(base).resolve()
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="locality-", dir=base) as temporary:
        root = Path(temporary)
        page_tests(str(exe), cc, root)
        locality_tests(str(exe), cc, root)
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", default="goose++")
    parser.add_argument("--cc", default="gcc", choices=("gcc", "clang"))
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        print(check_native_locality(args.exe, args.cc, directory) or "native pages and locality ok")
