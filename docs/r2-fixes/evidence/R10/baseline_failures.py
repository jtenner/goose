#!/usr/bin/env python3
"""Run the full suite's failed checks on the retained baseline compiler."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root / 'test'))
import run_tests

p = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--compiler', type=Path, default=root / 'build-r2-r10/baseline-goose')
parser.add_argument('--label', default='baseline')
args = parser.parse_args()
compiler = args.compiler.resolve()
expected = hashlib.sha256(compiler.read_bytes()).hexdigest()
if compiler.name == 'baseline-goose':
    assert expected == json.loads((p / 'baseline-provenance.json').read_text())['compiler_sha256']
os.environ['GOOSE_HOME'] = str(root / 'build/goose-home')
os.environ['GOOSE_GFX_HEADLESS'] = '1'
records = []
for name, cmd in [
    ('expected-warnings appended_literals.goose', [str(compiler), '--stats', '--roundtrip', '--check', str(root / 'test/typing/appended_literals.goose')]),
    ('benchmark declarations', [sys.executable, str(root / 'test/bench_declarations.py'), str(compiler)]),
    ('benchmark runtime', [sys.executable, str(root / 'test/bench_runtime.py'), str(compiler)]),
    ('benchmark checksums', [sys.executable, str(root / 'test/bench_checksums.py'), str(compiler)]),
]:
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
    record = {'name':name,'argv':cmd,'cwd':str(root),'env':{k:os.environ[k] for k in ['GOOSE_HOME','GOOSE_GFX_HEADLESS','CMAKE_BUILD_PARALLEL_LEVEL']},'status':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
    if name.startswith('expected-warnings'):
        runner = run_tests.Runner(compiler,1)
        record['suite_warning_check_passed'] = runner.check_warnings(root / 'test/typing/appended_literals.goose', r.stdout, r.stderr)
        runner.flush()
        record['suite_failures'] = runner.failures
    print(name, 'status', r.returncode, 'lock contention', 'shared-native benchmark lock unavailable or occupied' in r.stderr)
    print(r.stderr[-1500:])
    records.append(record)
(p / (args.label + '-suite-checks.json')).write_text(json.dumps({'compiler_sha256':expected,'checks':records},indent=2)+'\n')

raise SystemExit(0 if all(r['status'] == 0 and r.get('suite_warning_check_passed', True) for r in records) else 1)
