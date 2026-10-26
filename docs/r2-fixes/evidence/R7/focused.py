#!/usr/bin/env python3
"""R7 correctness checks; no workload timing or performance measurements."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('phase', choices=('baseline', 'fixed', 'area'))
args = parser.parse_args()
exe = ROOT / 'build-r2-r7/goose'
rows = []

def run(command, status, output=None, diagnostics=()):
    p = subprocess.run([str(a) for a in command], cwd=ROOT, capture_output=True, text=True)
    ok = p.returncode == status
    if output is not None:
        ok &= p.stdout == output
    ok &= all(text in p.stderr for text in diagnostics)
    rows.append(dict(command=[str(a) for a in command], status=p.returncode,
                     stdout=p.stdout, stderr=p.stderr, passed=ok))
    return ok

if args.phase == 'area':
    files = sorted((ROOT / 'test/typing').glob('*.goose'))
    files += sorted((ROOT / 'test/errors_tc').glob('*.goose'))
    for f in files:
        errors = re.findall(r'^// error:\s*(.+)', f.read_text(), re.M)
        run([exe, 'check', f, '-O0'], 1 if errors else 0, diagnostics=errors)
else:
    positives = sorted((ROOT / 'test/typing').glob('break_value_return_*.goose'))
    negatives = sorted((ROOT / 'test/errors_tc').glob('break_value_reachable_*_suffix.goose'))
    for f in positives:
        broken = args.phase == 'baseline' and f.stem != 'break_value_return_controls'
        diagnostic = ('unknown function: unknown' if 'suffix' in f.stem else
                      'this construct mixes valueless and valued breaks' if 'valueless' in f.stem else
                      'branches have mismatched types: void vs i64' if 'join' in f.stem else
                      'function get can fall off the end without returning value(s)')
        run([exe, 'check', f, '-O0'], 1 if broken else 0,
            diagnostics=[diagnostic] if broken else [])
        if not broken:
            output = (ROOT / 'test/expected' / (f.stem + '.out')).read_text()
            for level in ('0', '2'):
                run([exe, 'run', f, '-O' + level], 0, output)
    for f in negatives:
        run([exe, 'check', f, '-O0'], 1, diagnostics=['unknown function: unknown'])
result = dict(phase=args.phase, executable_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              checks=len(rows), passed=sum(r['passed'] for r in rows), results=rows)
(EVIDENCE / (args.phase + '-focused.json')).write_text(json.dumps(result, indent=2) + '\n')
print(f"{args.phase}: {result['passed']}/{result['checks']} checks passed")
for row in rows:
    if not row['passed']:
        print(json.dumps(row, indent=2))
raise SystemExit(0 if result['passed'] == result['checks'] else 1)
