#!/usr/bin/env python3
"""Small regression check. Fails until discarded-value reassociation is fixed."""
import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
args = parser.parse_args()
fixture = Path(__file__).parent / 'fixtures' / 'reassoc_discarded_value.goose'
failed = False
for level in ('-O0', '-O2'):
    result = subprocess.run(
        [str(args.goose.resolve()), str(fixture.resolve()), level],
        capture_output=True, text=True,
    )
    lines = result.stdout.splitlines()
    actual = lines[-1] if lines else '<empty>'
    ok = result.returncode == 0 and actual == '3'
    print(f'{level}: expected 3; actual {actual}; exit {result.returncode}; {"PASS" if ok else "FAIL"}')
    if not ok:
        failed = True
        print(result.stderr, end='')
raise SystemExit(1 if failed else 0)
