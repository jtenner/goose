"""Run only the suite's four named failing functions on the verified baseline."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path.cwd()
EVIDENCE = ROOT / 'docs/r2-fixes/evidence/R5'
BASELINE = '3ef85aa33971632971c80665f4b3dca7d4131dbc'
INFO = json.loads((EVIDENCE / 'closeout-baseline-availability.json').read_text())
EXE = Path(INFO['executable'])
LOCK_ERROR = 'shared-native benchmark lock unavailable or occupied'
SCRIPTS = ('bench_declarations.py', 'bench_runtime.py', 'bench_checksums.py', 'bench_compatibility.py')
assert hashlib.sha256(EXE.read_bytes()).hexdigest() == INFO['sha256']
records = []
for script in SCRIPTS:
    source = ROOT / 'test' / script
    expected = subprocess.check_output(['git', 'show', BASELINE + ':test/' + script])
    assert source.read_bytes() == expected, script
    label = 'baseline-' + source.stem
    command = [sys.executable, str(source), str(EXE)]
    with (EVIDENCE / (label + '.stdout')).open('wb') as out, (EVIDENCE / (label + '.stderr')).open('wb') as err:
        result = subprocess.run(command, cwd=ROOT, stdout=out, stderr=err)
    stdout = (EVIDENCE / (label + '.stdout')).read_text()
    stderr = (EVIDENCE / (label + '.stderr')).read_text()
    lock = LOCK_ERROR in stdout + stderr
    record = {'name': source.stem, 'command': command, 'exit_status': result.returncode,
              'script_sha256': hashlib.sha256(expected).hexdigest(),
              'script_matches_original_baseline': True, 'same_lock_diagnostic': lock,
              'classification': 'observed original-baseline lock contention' if result.returncode and lock
                  else 'passed on original baseline' if result.returncode == 0 else 'needs investigation',
              'stdout': label + '.stdout', 'stderr': label + '.stderr'}
    records.append(record)
    print(json.dumps(record), flush=True)
assert hashlib.sha256(EXE.read_bytes()).hexdigest() == INFO['sha256']
summary = {'original_baseline': BASELINE, 'executable': str(EXE), 'baseline_compiler_sha256': INFO['sha256'],
           'environment': {k: os.environ.get(k) for k in ('PATH', 'CMAKE_BUILD_PARALLEL_LEVEL', 'GOOSE_HOME', 'GOOSE_GFX_HEADLESS')},
           'cwd': str(ROOT), 'records': records,
           'fixed_compiler_sha256_after': hashlib.sha256((ROOT / 'build-r5/goose').read_bytes()).hexdigest()}
(EVIDENCE / 'closeout-baseline-failures.json').write_text(json.dumps(summary, indent=2) + '\n')
sys.exit(int(any(r['classification'] == 'needs investigation' for r in records)))
