#!/usr/bin/env python3
"""Small UTF-8 and EOF checks, plus valid UTF-8 and CRLF controls."""
import argparse
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
fixtures = Path(__file__).parent / 'fixtures'
failed = False
cases = [
    ('large float', 'format_large_float.goose', b'', ['4503599627370497']),
    ('UTF-8', 'utf8_replacement.goose', b'', ['65533', '65', '162']),
    ('CR at EOF', 'read_line_eof.goose', b'ab\r', ['true', '97', '98', '13', 'false']),
    ('CRLF control', 'read_line_eof.goose', b'ab\r\n', ['true', '97', '98', 'false']),
]
for name, fixture, data, expected in cases:
    result = subprocess.run(
        [str(args.goose.resolve()), str((fixtures / fixture).resolve()),
         '-O0', '--stdlib', str(root / 'stdlib')],
        input=data, capture_output=True,
    )
    actual = result.stdout.decode().splitlines()
    ok = result.returncode == 0 and actual == expected
    failed |= not ok
    print(f'{name}: expected {expected}; actual {actual}; {"PASS" if ok else "FAIL"}')
    if result.returncode:
        print(result.stderr.decode(), end='')
raise SystemExit(1 if failed else 0)
