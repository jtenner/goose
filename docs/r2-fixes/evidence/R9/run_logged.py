#!/usr/bin/env python3
"""Save a command and its streams without collecting timing data."""
import json
from pathlib import Path
import subprocess
import sys

name, *command = sys.argv[1:]
prefix = Path(__file__).resolve().parent / name
with prefix.with_suffix(".stdout").open("w") as out, prefix.with_suffix(".stderr").open("w") as err:
    result = subprocess.run(command, stdout=out, stderr=err)
prefix.with_suffix(".json").write_text(json.dumps({
    "command": command, "returncode": result.returncode,
    "stdout": prefix.with_suffix(".stdout").name,
    "stderr": prefix.with_suffix(".stderr").name,
}, indent=2) + "\n")
print(f"{name}: exit {result.returncode}", flush=True)
sys.exit(result.returncode)
