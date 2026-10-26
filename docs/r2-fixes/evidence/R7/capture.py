#!/usr/bin/env python3
"""Capture correctness subprocess evidence without workload timing."""
import json
import os
from pathlib import Path
import subprocess
import sys

outdir = Path(__file__).resolve().parent
root = outdir.parents[3]
label, *command = sys.argv[1:]
record = dict(command=command, cwd=str(root), environment={
    key: os.environ.get(key) for key in
    ('PATH', 'GOOSE_HOME', 'GOOSE_GFX_HEADLESS', 'CMAKE_BUILD_PARALLEL_LEVEL')})
with (outdir / (label + '.stdout')).open('w') as out, \
     (outdir / (label + '.stderr')).open('w') as err:
    child = subprocess.Popen(command, cwd=root, stdout=out, stderr=err)
    record.update(wrapper_pid=os.getpid(), child_pid=child.pid)
    (outdir / (label + '-active.json')).write_text(json.dumps(record, indent=2) + '\n')
    record['status'] = child.wait()
(outdir / (label + '.json')).write_text(json.dumps(record, indent=2) + '\n')
print(label, 'status', record['status'])
print((outdir / (label + '.stdout')).read_text()[-5000:])
print((outdir / (label + '.stderr')).read_text()[-5000:])
raise SystemExit(record['status'] if record['status'] >= 0 else 1)
