#!/usr/bin/env python3
"""Record unlanded branch source comparisons at fixed commit IDs. No builds."""
import json
from pathlib import Path
import re
import subprocess


def git(*args):
    return subprocess.check_output(['git', *args], text=True)


evidence = Path(__file__).parent / 'evidence'
baseline = git('rev-parse', 'master').strip()
refs = git('for-each-ref', '--format=%(refname:short) %(objectname) %(symref)',
           'refs/heads', 'refs/remotes')
refs = '\n'.join(line.rstrip() for line in refs.splitlines()) + '\n'
patterns = {
    'src/optimize.h': [r'Node \*CloneLit\(.*?\n    }',
                       r'Node \*OptStmt\(.*?\n    }',
                       r'inline Node \*FltLit::Opt\([^\n]+',
                       r'inline Node \*AsCast::Opt\(.*?\n}'],
    'src/typecheck_nodes.h': [r'inline Val FltLit::Check\(.*?\n}'],
    'src/codegen_nodes.h': [r'inline string FltLit::CgX\(.*?\n}'],
}
base_sources = {path: git('show', f'{baseline}:{path}') for path in patterns}
checks = []
ancestry_checks = []
for line in refs.splitlines():
    fields = line.split()
    if len(fields) > 2:  # Skip symbolic remote HEAD refs.
        continue
    ref, sha = fields
    ancestry = subprocess.run(['git', 'merge-base', '--is-ancestor', sha, baseline])
    ancestry_checks.append({'branch': ref, 'head': sha,
                            'is_ancestor_exit_status': ancestry.returncode})
    if ancestry.returncode == 0:
        continue
    if ancestry.returncode != 1:
        raise RuntimeError(f'Ancestry check failed: {ref}: {ancestry.returncode}')
    check = {'branch': ref, 'head': sha, 'same_trace_sections': True, 'sections': []}
    for path, pats in patterns.items():
        source = git('show', f'{sha}:{path}')
        for pattern in pats:
            old = re.search(pattern, base_sources[path], re.S)
            new = re.search(pattern, source, re.S)
            if not old or not new:
                raise RuntimeError(f'Missing source section: {ref}:{path}:{pattern}')
            same = old.group(0) == new.group(0)
            check['same_trace_sections'] &= same
            check['sections'].append({'file': path, 'pattern': pattern,
                                      'equal_to_master': same})
    check['changed_source_files'] = git('diff', '--name-only',
                                       f'{baseline}...{sha}', '--', 'src').splitlines()
    checks.append(check)
evidence.joinpath('branch_refs.txt').write_text(refs)
evidence.joinpath('branch_scan.json').write_text(json.dumps({
    'master': baseline,
    'method': 'Compare frozen branch commit IDs; exclude commits already in master.',
    'ancestry_checks': ancestry_checks,
    'unlanded_branches': checks,
}, indent=2) + '\n')
for check in checks:
    print(check['branch'], check['head'], 'same sections:', check['same_trace_sections'])
