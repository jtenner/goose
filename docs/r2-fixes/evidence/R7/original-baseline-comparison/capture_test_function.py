import contextlib
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
import traceback

script, exe, destination = sys.argv[1:]
script = Path(script).resolve()
destination = Path(destination)
real_run = subprocess.run
calls = []
def recorded_run(*args, **kwargs):
    result = real_run(*args, **kwargs)
    command = [str(x) for x in result.args]
    entry = dict(command=command, status=result.returncode,
                 stdout=result.stdout, stderr=result.stderr)
    if '--json' in command:
        path = Path(command[command.index('--json') + 1])
        if path.exists():
            entry['json_artifact'] = path.read_text()
    calls.append(entry)
    return result
subprocess.run = recorded_run
sys.argv = [str(script), exe]
status = 0
with (destination.with_suffix('.stdout')).open('w') as stdout, \
     (destination.with_suffix('.stderr')).open('w') as stderr, \
     contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
    try:
        runpy.run_path(str(script), run_name='__main__')
    except SystemExit as error:
        status = error.code or 0
    except Exception:
        traceback.print_exc()
        status = 1
record = dict(script=str(script), script_sha256=hashlib.sha256(script.read_bytes()).hexdigest(),
              executable=exe, executable_sha256=hashlib.sha256(Path(exe).read_bytes()).hexdigest(),
              status=status, calls=calls, environment={key:os.environ.get(key) for key in ('PATH','GOOSE_HOME','GOOSE_GFX_HEADLESS','CMAKE_BUILD_PARALLEL_LEVEL')})
destination.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
raise SystemExit(status)
