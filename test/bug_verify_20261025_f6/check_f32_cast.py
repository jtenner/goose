#!/usr/bin/env python3
"""Check finding 6 only. Exit 1 means a wrong value; exit 2 means a run error."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
parser.add_argument('--evidence', type=Path)
args = parser.parse_args()
compiler = args.goose.resolve()
fixture = Path(__file__).parent / 'fixtures/f32_cast.goose'
expected = ['16777216', 'true', '16777216', 'true', '16777217', 'true']
names = ['constant f32 to i64', 'constant f32 to f64',
         'stored f32 to i64 control', 'stored f32 to f64 control',
         'f64 to i64 control', 'f64 equality control']
record = {
    'compiler': str(compiler),
    'compiler_sha256': hashlib.sha256(compiler.read_bytes()).hexdigest(),
    'fixture_sha256': hashlib.sha256(fixture.read_bytes()).hexdigest(),
    'runs': [],
}
status = 0
for level in ('-O0', '-O2'):
    command = [str(compiler), str(fixture.resolve()), level]
    result = subprocess.run(command, capture_output=True, text=True)
    actual = result.stdout.splitlines()
    run = {'command': command, 'exit_status': result.returncode,
           'stdout': result.stdout, 'stderr': result.stderr, 'checks': []}
    record['runs'].append(run)
    if result.returncode or len(actual) != len(expected):
        status = 2
        print(f'{level}: run error: exit {result.returncode}; stdout={result.stdout!r}')
        print(result.stderr, end='')
        continue
    for name, want, got in zip(names, expected, actual):
        ok = want == got
        status = max(status, int(not ok))
        run['checks'].append({'name': name, 'expected': want, 'actual': got, 'pass': ok})
        print(f'{level} {name}: expected {want}; actual {got}; {"PASS" if ok else "FAIL"}')
record['checker_exit_status'] = status
if args.evidence:
    args.evidence.write_text(json.dumps(record, indent=2) + '\n')
raise SystemExit(status)
