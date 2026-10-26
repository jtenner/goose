#!/usr/bin/env python3
"""Focused semantic checks. Exit 1 while either valid block call is rejected."""
import argparse
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parent
cases = [
    ("block_untyped", "3\n", "not fixed-size and is not copied implicitly"),
    ("block_typed", "3\n", None),
    ("named_untyped", "3\n", None),
    ("block_generic_slice", "2\n", "branches have mismatched types: i64[2] vs i64[3]"),
    ("block_concrete_slice", "2\n", None),
]
failed = False
for name, expected, known_error in cases:
    proc = subprocess.run([args.goose, str(root / (name + ".goose")), "-O0"],
                          capture_output=True, text=True)
    ok = proc.returncode == 0 and proc.stdout == expected
    print(f"{name}: expected {expected.strip()!r}, exit {proc.returncode}, "
          f"stdout {proc.stdout.strip()!r}: {'PASS' if ok else 'FAIL'}")
    if not ok:
        failed = True
        print(proc.stderr, end="")
        if known_error and known_error not in proc.stderr:
            print("UNEXPECTED FAILURE: known diagnostic was absent")
raise SystemExit(1 if failed else 0)
