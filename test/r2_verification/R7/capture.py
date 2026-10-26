#!/usr/bin/env python3
"""Save a command's exact output and exit status. Do not record durations."""
import json
from pathlib import Path
import subprocess
import sys

stem = Path(sys.argv[1])
command = sys.argv[2:]
stem.parent.mkdir(parents=True, exist_ok=True)
with stem.with_suffix('.stdout').open('wb') as out, stem.with_suffix('.stderr').open('wb') as err:
    run = subprocess.run(command, stdout=out, stderr=err, check=False)
record = {'cwd': str(Path.cwd()), 'command': command, 'exit_status': run.returncode,
          'stdout_path': str(stem.with_suffix('.stdout')), 'stderr_path': str(stem.with_suffix('.stderr'))}
stem.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record), flush=True)
sys.exit(run.returncode)
