"""Repeat only the five functional scripts that failed in the full suite."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[4]
ev = Path(__file__).resolve().parent
phase = sys.argv[1]
exe = root / 'build-r2-fix/goose'
# Same setup as test/run_tests.py before these script calls.
os.environ['GOOSE_HOME'] = str(root / 'build/goose-home')
os.environ['GOOSE_GFX_HEADLESS'] = '1'
results = []
for script, name in [('bench_declarations.py', 'benchmark declarations'),
                     ('bench_runtime.py', 'benchmark runtime'),
                     ('bench_checksums.py', 'benchmark checksums'),
                     ('bench_thermal.py', 'benchmark thermal'),
                     ('bench_compatibility.py', 'benchmark compatibility')]:
 command = [sys.executable, str(root / 'test' / script), str(exe)]
 p = subprocess.run(command, cwd=root, capture_output=True, text=True)
 label = phase + '-' + script.removesuffix('.py')
 (ev / (label + '.stdout')).write_text(p.stdout)
 (ev / (label + '.stderr')).write_text(p.stderr)
 r = dict(name=name, command=command, cwd=str(root), exit=p.returncode, stdout=p.stdout, stderr=p.stderr,
          lock_failure='shared-native benchmark lock unavailable or occupied' in p.stdout+p.stderr)
 results.append(r)
 print(name, 'exit',p.returncode,'lock failure',r['lock_failure'],flush=True)
record = dict(results=results,passed=sum(r['exit']==0 for r in results),failed=sum(r['exit']!=0 for r in results),
              compiler_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              environment={k:os.environ.get(k) for k in ['PATH','CMAKE_BUILD_PARALLEL_LEVEL','GOOSE_HOME','GOOSE_GFX_HEADLESS']})
(ev / (phase + '-suite-failures.json')).write_text(json.dumps(record, indent=2)+'\n')
sys.exit(bool(record['failed']))
