"""Check R12 diagnostics and nearby alias/const controls; retain process output."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
exe = root / 'build-r2-r12/goose'
phase = sys.argv[1]
records = []


def run(args, expected_status, expected_text=None, expected_stdout=None):
    command = [str(exe), *map(str, args)]
    proc = subprocess.run(command, cwd=root, capture_output=True, text=True)
    passed = proc.returncode == expected_status
    if expected_text is not None:
        passed &= expected_text in proc.stderr
    if expected_stdout is not None:
        passed &= proc.stdout == expected_stdout
    records.append(dict(command=command, exit_status=proc.returncode,
                        stdout=proc.stdout, stderr=proc.stderr, passed=passed))


# Use the same error markers and parse-success guard as the normal test runner.
errors = sorted(set((root / 'test/errors_tc').glob('alias_const_chain_*.goose')) |
                set((root / 'test/errors_tc').glob('const_struct_*.goose')) |
                set((root / 'test/errors_tc').glob('const_self_relative_*.goose')))
for path in errors:
    source = path.read_text()
    markers = re.findall(r'^// error: (.+)$', source, re.M)
    run(['check', path], 1, markers[0])
    records[-1]['passed'] &= 'parsed ok:' in records[-1]['stderr']
    records[-1]['passed'] &= all(m in records[-1]['stderr'] for m in markers)
for path in sorted((root / 'test/errors').glob('alias_cycle*.goose')):
    marker = re.search(r'^// error: (.+)$', path.read_text(), re.M)[1]
    run(['--parse', path], 1, marker)
for name in ('alias_const_chain_controls', 'type_aliases', 'const_struct_slots'):
    path = root / 'test/typing' / (name + '.goose')
    run(['--roundtrip', '--check', path], 0, 'typechecked ok')
    expected = (root / 'test/expected' / (name + '.out')).read_text().rstrip('\n') + '\n'
    for opt in ('-O0', '-O2'):
        run(['run', opt, path], 0, expected_stdout=expected)

result = dict(compiler_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              commands=records, passed=sum(r['passed'] for r in records),
              failed=sum(not r['passed'] for r in records))
Path(__file__).with_name(phase + '_results.json').write_text(json.dumps(result, indent=2) + '\n')
print(f"{result['passed']} passed; {result['failed']} failed; {len(records)} checks")
for rec in records:
    if not rec['passed']:
        print('FAIL', ' '.join(rec['command']), 'status', rec['exit_status'])
        print(rec['stdout'], rec['stderr'])
sys.exit(bool(result['failed']))
