#!/usr/bin/env python3
"""Check only the large fixed-decimal formatting finding and small controls.

Exit 1 means at least one output differs from the required result.
No timing or performance data is collected.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--goose', required=True, type=Path)
parser.add_argument('--evidence-dir', required=True, type=Path)
args = parser.parse_args()
here = Path(__file__).resolve().parent
root = here.parents[1]
exe = args.goose.resolve()
fixture = here / 'fixture.goose'
cases = [
    ('input integer cast', '4503599627370497'),
    ('addition trace', '4503599627370498'),
    ('large odd integer', '4503599627370497'),
    ('lower even control', '4503599627370496'),
    ('upper even control', '4503599627370498'),
    ('negative odd integer', '-4503599627370497'),
    ('half-up control', '4'),
    ('two-decimal control', '0.01'),
]
command = [str(exe), str(fixture), '-O0', '--stdlib', str(root / 'stdlib')]
exe_hash = sha256(exe)
result = subprocess.run(command, input=b'', capture_output=True)
actual = result.stdout.decode().splitlines()
ok = result.returncode == 0 and actual == [value for _, value in cases]
report = []
for index, (name, expected) in enumerate(cases):
    value = actual[index] if index < len(actual) else '<missing>'
    report.append(f'{name}: expected {expected}; actual {value}; '
                  f'{"PASS" if value == expected else "FAIL"}')
if len(actual) != len(cases):
    report.append(f'expected {len(cases)} lines; actual {len(actual)}')
report.append(f'Goose exit: {result.returncode}')
report.append(f'Checker exit: {0 if ok else 1}')
evidence = args.evidence_dir
evidence.mkdir(parents=True, exist_ok=True)
(evidence / 'stdout.txt').write_bytes(result.stdout)
(evidence / 'stderr.txt').write_bytes(result.stderr)
(evidence / 'result.txt').write_text('\n'.join(report) + '\n')
metadata = {
    'command': command,
    'compiler_sha256_before': exe_hash,
    'compiler_sha256_after': sha256(exe),
    'stdlib_sha256': sha256(root / 'stdlib/std.goose'),
    'fixture_sha256': sha256(fixture),
    'source_master': subprocess.check_output(
        ['git', 'rev-parse', 'master'], cwd=root, text=True).strip(),
    'goose_exit': result.returncode,
    'checker_exit': 0 if ok else 1,
}
(evidence / 'run.json').write_text(json.dumps(metadata, indent=2) + '\n')
print('\n'.join(report))
raise SystemExit(0 if ok else 1)
