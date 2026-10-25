#!/usr/bin/env python3
"""Check one tail-recursion defect. Exit 1 when a result is wrong."""
import argparse
import json
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
parser.add_argument('--evidence-dir', required=True, type=Path)
args = parser.parse_args()
fixture = Path(__file__).parent / 'fixtures/abandoned_accumulator.goose'
args.evidence_dir.mkdir(parents=True, exist_ok=True)
expected = ['0', '100', '110', '120']
records = []
failed = False
for level in ('-O0', '-O2'):
    command = [str(args.goose.resolve()), str(fixture.resolve()), level]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    actual = result.stdout.splitlines()
    record = dict(command=command, exit_code=result.returncode,
                  expected=expected, actual=actual)
    records.append(record)
    (args.evidence_dir / f'{level[1:]}.stdout.txt').write_text(result.stdout)
    (args.evidence_dir / f'{level[1:]}.stderr.txt').write_text(result.stderr)
    if result.returncode or len(actual) != len(expected):
        failed = True
        print(f'{level}: exit {result.returncode}; stdout={result.stdout!r}; FAIL')
        continue
    for n, (want, got) in enumerate(zip(expected, actual)):
        ok = got == want
        failed |= not ok
        status = 'PASS' if ok else 'FAIL'
        print(f'{level} leave_arg({n}): expected {want}; actual {got}; {status}')
(args.evidence_dir / 'results.json').write_text(json.dumps(records, indent=2) + '\n')
raise SystemExit(1 if failed else 0)
