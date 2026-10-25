#!/usr/bin/env python3
"""Check only the earlier tail-call argument value; no performance checks."""
import argparse
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--goose", required=True, type=Path)
args = parser.parse_args()
fixture = Path(__file__).with_name("tail_argument.goose").resolve()
failed = False
for level in ("-O0", "-O2"):
    command = [str(args.goose.resolve()), str(fixture), level]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    print(f"command: {command!r}")
    print(f"exit: {result.returncode}")
    print(f"stdout: {result.stdout!r}")
    print(f"stderr: {result.stderr!r}")
    actual = result.stdout.splitlines()
    valid = result.returncode == 0 and len(actual) == 2
    failed |= not valid
    if not valid:
        print(f"{level}: FAIL (expected two output lines and exit 0)")
        continue
    for name, got in zip(("base case", "argument snapshot"), actual):
        ok = got == "7"
        failed |= not ok
        print(f"{level} {name}: expected 7; actual {got}; {'PASS' if ok else 'FAIL'}")
raise SystemExit(1 if failed else 0)
