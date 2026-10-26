#!/usr/bin/env python3
"""Keep raw evidence for only round 2 finding R5; no timing or product edits."""
import hashlib
import json
import pathlib
import platform
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "test/bug_hunt_r2/tinycc"
WORK = pathlib.Path(__file__).resolve().parent
EVIDENCE = ROOT / "docs/r2-verification/evidence/R5"
GOOSE = ROOT / "build-r2-verify/goose"
RECORDS = []


def run(name, command):
    command = list(map(str, command))
    result = subprocess.run(command, cwd=ROOT, capture_output=True)
    stdout = EVIDENCE / (name + ".stdout")
    stderr = EVIDENCE / (name + ".stderr")
    stdout.write_bytes(result.stdout)
    stderr.write_bytes(result.stderr)
    RECORDS.append({
        "name": name, "command": command,
        "cwd": str(ROOT), "exit_status": result.returncode,
        "stdout": str(stdout.relative_to(ROOT)),
        "stderr": str(stderr.relative_to(ROOT)),
    })
    (EVIDENCE / "runs.json").write_text(json.dumps(RECORDS, indent=2) + "\n")
    if result.returncode:
        raise RuntimeError(f"{name}: exit {result.returncode}; see {stderr}")
    return result.stdout.decode()


def main():
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise SystemExit("R5 requires Linux x86-64")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    compiler = json.loads((EVIDENCE / "compiler.json").read_text())
    assert hashlib.sha256(GOOSE.read_bytes()).hexdigest() == compiler["sha256"]
    assert not subprocess.check_output([
        "git", "diff", compiler["baseline"], "--", "src", "third_party",
        "CMakeLists.txt", "cmake", "stdlib",
    ], cwd=ROOT)
    library = WORK / "libmixed.so"
    run("library-build", ["cc", "-O2", "-shared", "-fPIC",
                          FIXTURES / "mixed_abi.c", "-o", library])
    run("library-assembly", ["cc", "-O2", "-S", FIXTURES / "mixed_abi.c",
                             "-o", EVIDENCE / "mixed_abi.s"])
    declarations = (FIXTURES / "mixed_abi.goose").read_text().split("fn main()", 1)[0]
    declarations = declarations.replace("/tmp/goose-r2-tinycc/libmixed.so", str(library))
    cases = {
        "argument": ('''fn main() {
    print(scalar_i(42));
    print(scalar_f(3.5));
    print(mixed_in(Mixed {42, 3.5}, 7.25));
}
''', "1\n1\n1\n"),
        "return": ('''fn main() {
    let m = mixed_out();
    print(m.x == 42);
    print(m.y == 3.5);
}
''', "true\ntrue\n"),
    }
    observations = []
    for name, (body, expected) in cases.items():
        source = WORK / (name + ".goose")
        source.write_text(declarations + body)
        for level in ("-O0", "-O2"):
            label = name + "-" + level[1:]
            common = [GOOSE, level, "--stdlib", ROOT / "stdlib"]
            jit = run(label + "-jit", [*common, source])
            cfile = WORK / (label + ".c")
            run(label + "-emit", [*common, "--standalone", "-o", cfile, source])
            binary = WORK / (label + ".native")
            run(label + "-native-build", ["cc", "-O2", cfile, "-lm", "-ldl", "-o", binary])
            native = run(label + "-native", [binary])
            observation = {"case": name, "goose_optimization": level,
                           "expected": expected, "jit": jit, "native": native,
                           "jit_matches": jit == expected, "native_matches": native == expected}
            observations.append(observation)
            print(json.dumps(observation), flush=True)
    assert hashlib.sha256(GOOSE.read_bytes()).hexdigest() == compiler["sha256"]
    (EVIDENCE / "results.json").write_text(json.dumps(observations, indent=2) + "\n")
    return int(any(not r["jit_matches"] or not r["native_matches"] for r in observations))


if __name__ == "__main__":
    sys.exit(main())
