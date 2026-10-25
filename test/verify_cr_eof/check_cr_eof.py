#!/usr/bin/env python3
"""Build only the C runtime from a known commit; test CR at EOF and controls.

Exit 1 means at least one contract check failed. No prebuilt Goose binary,
full compiler build, suite, benchmark, or timing measurement is used.
"""
import argparse
import hashlib
from pathlib import Path
import platform
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="master")
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    commit = git("rev-parse", args.ref + "^{commit}").decode().strip()
    print("source_commit:", commit)
    print("host:", platform.system(), platform.machine())
    print("compiler:", subprocess.check_output([args.cc, "--version"], text=True).splitlines()[0])
    with tempfile.TemporaryDirectory(prefix="goose-cr-eof-") as tmp:
        tmp = Path(tmp)
        for name in ("runtime.h", "runtime_impl.h", "runtime_threads.h", "runtime_ext.h", "runtime_os.h"):
            data = git("show", f"{commit}:src/runtime/{name}")
            (tmp / name).write_bytes(data)
            print(name + "_sha256:", hashlib.sha256(data).hexdigest())
        harness = HERE / "read_line.c"
        print("harness_sha256:", hashlib.sha256(harness.read_bytes()).hexdigest())
        exe = tmp / "read_line"
        command = [args.cc, "-std=c11", "-O0", "-I", str(tmp), str(harness), "-o", str(exe), "-lm", "-ldl", "-pthread"]
        print("build:", "cc -std=c11 -O0 -I <snapshot> test/verify_cr_eof/read_line.c -o <temporary-exe> -lm -ldl -pthread")
        build = subprocess.run(command, capture_output=True, text=True)
        print("build_exit:", build.returncode)
        if build.stdout:
            print(build.stdout, end="")
        if build.stderr:
            print(build.stderr, end="")
        if build.returncode:
            return 2
        print("executable_sha256:", hashlib.sha256(exe.read_bytes()).hexdigest())
        cases = [
            ("CR at EOF", b"ab\r", b"", ["true", "97", "98", "13", "false"]),
            ("CRLF control", b"ab\r\n", b"", ["true", "97", "98", "false"]),
            ("LF control", b"ab\n", b"", ["true", "97", "98", "false"]),
            ("plain EOF control", b"ab", b"", ["true", "97", "98", "false"]),
            ("empty EOF control", b"", b"", ["false", "false"]),
            ("CR-only EOF", b"\r", b"", ["true", "13", "false"]),
            ("empty CRLF control", b"\r\n", b"", ["true", "false"]),
            ("existing CR control", b"\n", b"x\r", ["true", "120", "13", "false"]),
        ]
        failures = 0
        for name, data, prefix, expected in cases:
            run = subprocess.run([str(exe), prefix.decode()], input=data, capture_output=True)
            actual = run.stdout.decode().splitlines()
            ok = run.returncode == 0 and actual == expected and not run.stderr
            failures += not ok
            print(f"{name}: input={data!r}; prefix={prefix!r}; expected={expected}; actual={actual}; exit={run.returncode}; {'PASS' if ok else 'FAIL'}")
            if run.stderr:
                print(run.stderr.decode(), end="")
        print(f"checks: {len(cases)}; failed: {failures}")
        return int(failures != 0)


if __name__ == "__main__":
    raise SystemExit(main())
