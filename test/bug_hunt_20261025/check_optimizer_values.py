#!/usr/bin/env python3
"""Four result checks in one tiny program; no timing or benchmark code."""
import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
args = parser.parse_args()
fixture = Path(__file__).parent / 'fixtures' / 'optimizer_values.goose'
expected = ['7', '110', '16777216', 'true']
names = ['argument snapshot', 'early return', 'f32 to integer', 'f32 to f64']
failed = False
for level in ('-O0', '-O2'):
    result = subprocess.run([str(args.goose.resolve()), str(fixture.resolve()), level],
                            capture_output=True, text=True)
    actual = result.stdout.splitlines()
    if result.returncode or len(actual) != len(expected):
        failed = True
        print(f'{level}: exit {result.returncode}, stdout={result.stdout!r}')
        print(result.stderr, end='')
        continue
    for name, want, got in zip(names, expected, actual):
        ok = got == want
        failed |= not ok
        print(f'{level} {name}: expected {want}; actual {got}; {"PASS" if ok else "FAIL"}')
raise SystemExit(1 if failed else 0)
