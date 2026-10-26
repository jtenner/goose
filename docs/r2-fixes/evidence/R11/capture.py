#!/usr/bin/env python3
"""Save command output and status without timing the command."""
import json
import subprocess
import sys
from pathlib import Path

stem, *command = sys.argv[1:]
root = Path(__file__).resolve().parent
with (root / (stem + ".stdout")).open("w") as out, (root / (stem + ".stderr")).open("w") as err:
    result = subprocess.run(command, stdout=out, stderr=err)
record = {"command": command, "cwd": str(Path.cwd()), "exit_status": result.returncode}
(root / (stem + ".json")).write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record))
for suffix in ("stdout", "stderr"):
    lines = (root / (stem + "." + suffix)).read_text(errors="replace").splitlines()
    if lines:
        print(suffix + ":\n" + "\n".join(lines[-12:]))
sys.exit(result.returncode)
