#!/usr/bin/env python3
"""Small regression check: type checking must apply each assignment once."""
import argparse
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goose", required=True, type=Path)
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    cases = [
        ("equality_recheck.goose", "false\n2\n"),
        ("equality_same_type.goose", "true\n2\n"),
        ("equality_bound_rhs.goose", "false\n2\n"),
        ("struct_infer_recheck.goose", "12\n"),
        ("struct_explicit_type.goose", "12\n"),
        ("pending_push_recheck.goose", "[1]2\n"),
        ("typed_push_control.goose", "[1]2\n"),
        ("pending_append_recheck.goose", "[1]2\n"),
        ("typed_append_control.goose", "[1]2\n"),
    ]
    failed = False
    for name, expected in cases:
        result = subprocess.run(
            [str(args.goose.resolve()), str(here / name), "-O0"],
            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        passed = result.returncode == 0 and result.stdout == expected
        print(f"{name}: exit={result.returncode}; expected={expected!r}; "
              f"actual={result.stdout!r}; {'PASS' if passed else 'FAIL'}")
        if not passed:
            failed = True
            print(result.stderr, file=sys.stderr, end="")
            if name.endswith("_recheck.goose"):
                specific = "cannot assign to let x" in result.stderr
                print(f"specific repeat-assignment diagnostic: {specific}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
