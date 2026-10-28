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
cases = []
for name in ['pending_push_recheck', 'pending_append_recheck', 'typed_push_control',
             'typed_append_control', 'pending_array_argument_effects',
             'pending_pool_elements', 'literal_array_arguments', 'empty_array_slice_args',
             'pending_pool_index_recheck', 'pending_pool_ref_recheck', 'appended_literals']:
    cases.append((root / 'test/typing' / (name + '.goose'), False))
for name in ['pending_push_double_assignment', 'pending_append_double_assignment',
             'pending_argument_unassigned']:
    cases.append((root / 'test/errors_tc' / (name + '.goose'), True))
results = []
for fixture, negative in cases:
    for level in ['0', '2']:
        cmd = [str(compiler), str(fixture), '-O' + level]
        r = subprocess.run(cmd, cwd=root, capture_output=True, text=True)
        if negative:
            diagnostic = ('variable x may be used before it is assigned' if fixture.stem == 'pending_argument_unassigned'
                          else 'cannot assign to let x')
            ok = r.returncode == 1 and not r.stdout and diagnostic in r.stderr
        else:
            expected = (root / 'test/expected' / (fixture.stem + '.out')).read_text()
            ok = r.returncode == 0 and r.stdout == expected and 'error:' not in r.stderr
            if fixture.stem == 'appended_literals':
                ok = ok and ': warning:' not in r.stderr
        if a.baseline and fixture.stem in ['pending_push_recheck', 'pending_append_recheck']:
            ok = r.returncode == 1 and not r.stdout and 'cannot assign to let x' in r.stderr
        if a.baseline and fixture.stem in ['pending_array_argument_effects',
                                         'pending_pool_index_recheck', 'pending_pool_ref_recheck', 'appended_literals']:
            var = 'a' if fixture.stem == 'pending_array_argument_effects' else 'x'
            ok = r.returncode == 1 and not r.stdout and ('cannot assign to let ' + var) in r.stderr
        results.append({'argv':cmd,'cwd':str(root),'source':fixture.read_text(),
                        'source_sha256':hashlib.sha256(fixture.read_bytes()).hexdigest(),
                        'status':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'matched':ok})
        print(f'{fixture.stem} -O{level}: status {r.returncode}; matched {ok}')
record = {'compiler_sha256':hashlib.sha256(compiler.read_bytes()).hexdigest(),'cases':results}
(evidence / (a.label + '-cases.json')).write_text(json.dumps(record,indent=2)+'\n')
raise SystemExit(0 if all(r['matched'] for r in results) else 1)
