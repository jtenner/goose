#!/usr/bin/env python3
"""Check the x86-64 SysV mixed integer/float ABI at the native boundary."""
import argparse
import pathlib
import platform
import subprocess
import tempfile

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
parser.add_argument("--cc", default="cc")
args = parser.parse_args()
if platform.system() != "Linux" or platform.machine() != "x86_64":
    raise SystemExit("This check requires Linux x86-64.")
root = pathlib.Path(__file__).resolve().parents[3]
fixtures = pathlib.Path(__file__).resolve().parent
goose = str(pathlib.Path(args.goose).resolve())
declarations = (fixtures / "mixed_abi.goose").read_text().split("fn main()", 1)[0]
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
    "reverse": ('''fn main() {
    print(reverse_in(Reverse {3.5, 42}));
    let m = reverse_out();
    print(m.x == 3.5);
    print(m.y == 42);
}
''', "1\ntrue\ntrue\n"),
    "exhaustion": ('''fn main() {
    print(mixed_after_5(1, 2, 3, 4, 5, Mixed {42, 3.5}, 7.25));
    print(mixed_after_6(1, 2, 3, 4, 5, 6, Mixed {42, 3.5}, 7.25));
    print(mixed_after_8f(1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0,
                         Mixed {42, 3.5}, 9));
}
''', "1\n1\n1\n"),
}

def run(command):
    result = subprocess.run(list(map(str, command)), capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"command: {command!r}\nexit: {result.returncode}\n"
                           f"stdout:\n{result.stdout}\nstderr:\n{result.stderr}")
    return result.stdout

failed = False
with tempfile.TemporaryDirectory(prefix="goose-r2-mixed-") as tmp:
    work = pathlib.Path(tmp)
    library = work / "libmixed.so"
    run([args.cc, "-O2", "-shared", "-fPIC", fixtures / "mixed_abi.c", "-o", library])
    for name, (main, expected) in cases.items():
        source = work / f"{name}.goose"
        source.write_text((declarations + main).replace(
            "/tmp/goose-r2-tinycc/libmixed.so", str(library)))
        print(f"{name} expected: {expected.splitlines()!r}")
        for level in ("-O0", "-O2"):
            common = [goose, level, "--stdlib", root / "stdlib"]
            actual = run([*common, source])
            print(f"{name} JIT {level}: {actual.splitlines()!r}")
            failed |= actual != expected
            cfile = work / "mixed.c"
            run([*common, "--standalone", "-o", cfile, source])
            binary = work / "mixed"
            run([args.cc, "-O2", cfile, "-lm", "-ldl", "-o", binary])
            actual = run([binary])
            print(f"{name} native {level}: {actual.splitlines()!r}")
            failed |= actual != expected
raise SystemExit(int(failed))
