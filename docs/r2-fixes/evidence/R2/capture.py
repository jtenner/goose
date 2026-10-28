#!/usr/bin/env python3
"""Record a correctness command without changing its environment."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
outdir = Path(__file__).resolve().parent
name, *command = sys.argv[1:]
result = subprocess.run(command, cwd=root, capture_output=True)
for stream in ('stdout', 'stderr'):
    (outdir / f'{name}.{stream}').write_bytes(getattr(result, stream))
record = dict(command=command, shell_command=shlex.join(command), cwd=str(root),
              exit=result.returncode, environment={k: os.environ.get(k) for k in
              ('PATH', 'CC', 'CXX', 'CMAKE_BUILD_PARALLEL_LEVEL', 'GOOSE_HOME')})
exe = root / 'build-r2-fix/goose'
if exe.exists():
    record['compiler_sha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
(outdir / f'{name}.json').write_text(json.dumps(record, indent=2) + '\n')
print(f'{name}: exit {result.returncode}; logs in {outdir}')
sys.exit(result.returncode)
