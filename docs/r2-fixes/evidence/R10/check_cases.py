#!/usr/bin/env python3
"""Check R10 outputs and retain exact subprocess results."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--label', required=True)
p.add_argument('--baseline', action='store_true')
p.add_argument('--compiler', type=Path)
a = p.parse_args()
root = Path(__file__).resolve().parents[4]
compiler = (a.compiler or root / 'build-r2-r10/goose').resolve()
evidence = Path(__file__).resolve().parent
positives = [
    'pending_push_recheck', 'pending_append_recheck',
    'typed_push_control', 'typed_append_control', 'pending_array_argument_effects',
    'pending_pool_elements', 'literal_array_arguments', 'empty_array_slice_args',
    'pending_pool_index_recheck', 'pending_pool_ref_recheck', 'appended_literals',
]
negatives = {
    'pending_push_double_assignment': 'cannot assign to let x',
    'pending_append_double_assignment': 'cannot assign to let x',
    'pending_argument_unassigned': 'variable x may be used before it is assigned',
}
baseline_defects = {
    'pending_push_recheck': 'cannot assign to let x',
    'pending_append_recheck': 'cannot assign to let x',
    'pending_array_argument_effects': 'cannot assign to let a',
    'pending_pool_index_recheck': 'cannot assign to let x',
    'pending_pool_ref_recheck': 'cannot assign to let x',
}
cases = [(root / 'test/typing' / (name + '.goose'), None) for name in positives]
cases += [(root / 'test/errors_tc' / (name + '.goose'), message)
          for name, message in negatives.items()]
results = []
for fixture, negative in cases:
    for level in ['0', '2']:
        cmd = [str(compiler), str(fixture), '-O' + level]
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        diagnostic = baseline_defects.get(fixture.stem, negative) if a.baseline else negative
        if diagnostic:
            ok = r.returncode == 1 and not r.stdout and diagnostic in r.stderr
        else:
            expected = (root / 'test/expected' / (fixture.stem + '.out')).read_text()
            ok = r.returncode == 0 and r.stdout == expected and 'error:' not in r.stderr
            if fixture.stem == 'appended_literals':
                ok = ok and ': warning:' not in r.stderr
        results.append({'argv':cmd, 'cwd':str(root), 'source':fixture.read_text(),
                        'source_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),
                        'status':r.returncode, 'stdout':r.stdout, 'stderr':r.stderr,
                        'expected_diagnostic':diagnostic, 'matched':ok})
        print(f'{fixture.stem} -O{level}: status {r.returncode}; matched {ok}')
assert len(results) == 28
record = {'compiler_sha256':hashlib.sha256(compiler.read_bytes()).hexdigest(), 'cases':results}
(evidence / (a.label + '-cases.json')).write_text(json.dumps(record, indent=2) + '\n')
print('checks:', len(results), 'matched:', sum(r['matched'] for r in results))
raise SystemExit(0 if all(r['matched'] for r in results) else 1)
