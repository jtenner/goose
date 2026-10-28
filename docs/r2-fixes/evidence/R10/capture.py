#!/usr/bin/env python3
"""Retain one correctness command, its streams, and its exit status."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

outdir = Path(__file__).resolve().parent
label, *cmd = sys.argv[1:]
if cmd and cmd[0] == '--':
    cmd.pop(0)
env = dict(os.environ, CMAKE_BUILD_PARALLEL_LEVEL='1')
with (outdir / (label + '.stdout')).open('wb') as out, (outdir / (label + '.stderr')).open('wb') as err:
    result = subprocess.run(cmd, stdout=out, stderr=err, env=env)
record = {'argv': cmd, 'cwd': os.getcwd(), 'env': {'CMAKE_BUILD_PARALLEL_LEVEL': '1'},
          'status': result.returncode}
compiler = Path('build-r2-r10/goose')
if compiler.exists():
    record['compiler_sha256'] = hashlib.sha256(compiler.read_bytes()).hexdigest()
record['head'] = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
record['product_diff'] = subprocess.check_output(['git', 'diff', 'HEAD', '--', 'src'], text=True)
(outdir / (label + '.json')).write_text(json.dumps(record, indent=2) + '\n')
print(label, 'status', result.returncode, flush=True)
print((outdir / (label + '.stdout')).read_text(errors='replace')[-1800:])
print((outdir / (label + '.stderr')).read_text(errors='replace')[-1800:])
sys.exit(result.returncode)
