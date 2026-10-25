#!/usr/bin/env python3
"""Compile only process.cpp and a no-child harness. Exit 1 means bug present."""
import argparse
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, default=Path(__file__).resolve().parents[2])
args = parser.parse_args()
root = args.source.resolve()
harness = Path(__file__).resolve().with_name('check.cpp')
print('source:', root, flush=True)
for name in ['src/process.cpp', 'src/process.h', 'src/includes.h', 'src/utils.h',
             'src/progress.h', 'third_party/subprocess/subprocess.h']:
    data = (root / name).read_bytes()
    print('SHA256', hashlib.sha256(data).hexdigest(), name, flush=True)
compiler = shlex.split(os.environ.get('CXX', 'c++'))
subprocess.run([*compiler, '--version'], check=True)
with tempfile.TemporaryDirectory(prefix='goose-stdin-check-') as tmp:
    binary = str(Path(tmp) / 'check')
    cmd = [*compiler, '-std=c++20', '-O0', '-g0', '-I' + str(root / 'src'),
           '-I' + str(root / 'third_party/subprocess'), str(harness),
           str(root / 'src/process.cpp'), '-ldl', '-o', binary]
    for symbol in ['pipe2', 'pipe', 'posix_spawnp', 'posix_spawn', 'fork', 'kill', 'read', 'waitpid']:
        cmd.append('-Wl,--wrap=' + symbol)
    print('BUILD', shlex.join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    print('BUILD PASS', flush=True)
    result = subprocess.run([binary], check=False)
    print('CHECK EXIT', result.returncode, flush=True)
    raise SystemExit(result.returncode)
