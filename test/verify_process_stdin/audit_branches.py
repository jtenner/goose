#!/usr/bin/env python3
"""Record process-source identity on all fetched branch tips. No builds."""
import subprocess


def git(*args):
    return subprocess.check_output(['git', *args], text=True).strip()


paths = ['src/process.cpp', 'src/process.h', 'third_party/subprocess/subprocess.h']
base = git('rev-parse', 'master')
print('local master:', base, flush=True)
print('origin/master:', git('rev-parse', 'origin/master'), flush=True)
print('hunt:', git('rev-parse', 'hunt/astra-goose-r1'), flush=True)
base_tree = git('ls-tree', base, '--', *paths)
print('master source blobs:\n' + base_tree, flush=True)
refs = git('for-each-ref', '--format=%(refname) %(objectname)',
           'refs/heads', 'refs/remotes').splitlines()
for row in refs:
    ref, sha = row.split()
    if ref.endswith('/HEAD'):
        continue
    landed = subprocess.run(['git', 'merge-base', '--is-ancestor', sha, base],
                            check=False).returncode
    if landed not in (0, 1):
        raise SystemExit('merge-base failed for ' + ref)
    tree = git('ls-tree', sha, '--', *paths)
    print(('LANDED' if landed == 0 else 'UNLANDED'), ref, sha,
          'ALL THREE BLOBS SAME' if tree == base_tree else 'SOURCE DIFFERS', flush=True)
    if tree != base_tree:
        print(tree, flush=True)
        print(git('diff', base, sha, '--', *paths), flush=True)
