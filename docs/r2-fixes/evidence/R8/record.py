#!/usr/bin/env python3
"""Retain exact command output and status for R8 correctness checks."""
import json
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
evidence = Path(__file__).resolve().parent
name, *command = sys.argv[1:]
with (evidence / (name + '.stdout')).open('wb') as out, (evidence / (name + '.stderr')).open('wb') as err:
    result = subprocess.run(command, cwd=root, stdout=out, stderr=err)
record = {'command': command, 'cwd': str(root), 'exit_status': result.returncode,
          'environment': {key: os.environ.get(key) for key in ('PATH', 'CC', 'CXX', 'CMAKE_BUILD_PARALLEL_LEVEL', 'GOOSE_HOME')}}
(evidence / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
print(f'{name}: exit {result.returncode}', flush=True)
raise SystemExit(result.returncode)
