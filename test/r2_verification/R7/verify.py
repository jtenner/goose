#!/usr/bin/env python3
"""Run only R7 cases and controls. Exit 0 when the reported defect is confirmed."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
here = Path(__file__).resolve().parent
out = root / 'docs/r2-verification/evidence/R7'
goose = root / 'build-r2-verify/goose'
identity = hashlib.sha256(goose.read_bytes()).hexdigest()
cases = [
    ('break_loop_return', True, 1, 'can fall off the end without returning value(s)'),
    ('break_block_return', True, 1, 'can fall off the end without returning value(s)'),
    ('break_unreachable_suffix', True, 1, 'unknown function: unknown'),
    ('loop_return_control', True, 0, None),
    ('block_return_control', True, 0, None),
    ('direct_return_suffix_control', True, 0, None),
    ('reachable_break_suffix_control', False, 1, 'unknown function: unknown'),
]
records = []
passed = True
for name, valid, status, diagnostic in cases:
    modes = ['check', 'run'] if status == 0 else ['check']
    for mode in modes:
        command = [str(goose), mode, str(here / (name + '.goose')), '-O0']
        run = subprocess.run(command, capture_output=True, text=True, check=False)
        ok = run.returncode == status
        if diagnostic:
            ok = ok and diagnostic in run.stdout + run.stderr
        if mode == 'run':
            ok = ok and run.stdout == '7\n'
        record = {'case': name, 'mode': mode, 'command': command,
                  'language_expected_valid': valid, 'expected_runtime_stdout': '7\n' if valid else None,
                  'exit_status': run.returncode, 'stdout': run.stdout, 'stderr': run.stderr,
                  'matches_reported_defect_or_control': ok, 'executable_sha256': identity}
        records.append(record)
        (out / (name + '-' + mode + '.json')).write_text(json.dumps(record, indent=2) + '\n')
        passed = passed and ok
        print(f'{name} {mode}: exit {run.returncode}; expected evidence match {ok}')
        print((run.stdout + run.stderr).rstrip())
assert hashlib.sha256(goose.read_bytes()).hexdigest() == identity, 'compiler changed during checks'
(out / 'results.json').write_text(json.dumps(records, indent=2) + '\n')
sys.exit(0 if passed else 1)
