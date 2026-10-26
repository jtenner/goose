#!/usr/bin/env python3
"""Check that alias and enum-mode resolution preserve const qualifiers."""
import argparse
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parent
cases = [
    "alias_const_enum",
    "written_const_enum",
    "alias_const_enum_nomode",
    "generic_const_enum",
    "generic_written_const_enum",
    "alias_const_chain_forward",
    "alias_const_chain_reverse",
    "alias_const_chain_direct",
]
failed = False
reason = "cannot assign through this path (const, or a read-only instantiation"
for name in cases:
    proc = subprocess.run([args.goose, "check", str(root / (name + ".goose"))],
                          capture_output=True, text=True)
    ok = proc.returncode != 0 and reason in proc.stderr
    print(f"{name}: expected const-write rejection, exit {proc.returncode}: "
          f"{'PASS' if ok else 'FAIL'}")
    if not ok:
        failed = True
        print(proc.stderr, end="")
raise SystemExit(1 if failed else 0)
