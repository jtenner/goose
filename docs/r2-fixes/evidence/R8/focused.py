#!/usr/bin/env python3
"""Check R8 fixtures and nearby controls, without timing workloads."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[4]
p = argparse.ArgumentParser()
p.add_argument('--exe', type=Path, required=True)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
exe = a.exe.resolve(strict=True)
a.output.mkdir(parents=True, exist_ok=True)
records = []
files = sorted((root/'test/typing').glob('u64_literal_*.goose'))
files += [root/'test/typing/literal_conditionals.goose']
files += sorted((root/'test/errors_tc').glob('u64_branch_*.goose'))
files += [root/'test/errors_tc/u64_break_signed_argument.goose', root/'test/errors_tc/negated_u64_literal.goose']
for f in files:
    errors = re.findall(r'^// error: (.+)$', f.read_text(), re.M)
    warnings = re.findall(r'^// warning: (.+)$', f.read_text(), re.M)
    modes = [('check', '0')] if errors else [('check', '0'), ('run', '0'), ('run', '2')]
    expected = None if errors else (root/'test/expected'/f.with_suffix('.out').name).read_text()
    for mode, level in modes:
        cmd = [str(exe), mode, str(f), '-O'+level]
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        passed = ((r.returncode == 1 and not r.stdout and all(e in r.stderr for e in errors)) if errors
                  else (r.returncode == 0 and r.stdout == (expected if mode == 'run' else '')))
        actual_warnings = re.findall(r'^\S.*?: warning: (.*)$', r.stderr, re.M)
        passed = passed and len(warnings) == len(actual_warnings) and all(
            any(w in actual for actual in actual_warnings) for w in warnings)
        record = {'command': cmd, 'cwd': str(root), 'exit_status': r.returncode,
                  'stdout': r.stdout, 'stderr': r.stderr, 'expected_errors': errors, 'expected_warnings': warnings,
                  'expected_stdout': expected if mode == 'run' else '', 'passed': passed,
                  'fixture_sha256': hashlib.sha256(f.read_bytes()).hexdigest()}
        stem = f.stem+'-'+mode+'-O'+level
        (a.output/(stem+'.stdout')).write_text(r.stdout)
        (a.output/(stem+'.stderr')).write_text(r.stderr)
        records.append(record)
        print(stem+': '+('PASS' if passed else 'FAIL'), flush=True)
        if not passed: print(r.stdout+r.stderr, flush=True)
summary = {'compiler_sha256': hashlib.sha256(exe.read_bytes()).hexdigest(),
           'records': records, 'passed': sum(r['passed'] for r in records),
           'failed': sum(not r['passed'] for r in records)}
(a.output/'results.json').write_text(json.dumps(summary, indent=2)+'\n')
print(f"{summary['passed']} passed; {summary['failed']} failed", flush=True)
raise SystemExit(bool(summary['failed']))
