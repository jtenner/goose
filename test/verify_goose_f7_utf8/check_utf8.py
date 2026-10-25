#!/usr/bin/env python3
"""Check only the hunt's malformed continuation case and valid control."""
import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--goose", required=True, type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
result = subprocess.run(
    [str(args.goose.resolve()), str(Path(__file__).with_name("utf8_replacement.goose")),
     "-O0", "--stdlib", str(root / "stdlib")],
    capture_output=True, text=True,
)
actual = result.stdout.splitlines()
expected = ["65533", "65", "162"]
print(f"compiler exit: {result.returncode}")
print(f"expected callbacks: {expected}")
print(f"actual callbacks: {actual}")
print(f"valid control: {'PASS' if result.returncode == 0 and actual[-1:] == ['162'] else 'FAIL'}")
ok = result.returncode == 0 and actual == expected
print(f"malformed continuation: {'PASS' if ok else 'FAIL'}")
if result.stderr:
    print("compiler stderr:")
    print(result.stderr, end="")
raise SystemExit(0 if ok else 1)
