#!/usr/bin/env python3
"""Save an R4 command's streams and status without timing it."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
name, *command = sys.argv[1:]
with (root / (name + ".stdout")).open("wb") as out, \
        (root / (name + ".stderr")).open("wb") as err:
    result = subprocess.run(command, stdout=out, stderr=err)
(root / (name + ".json")).write_text(json.dumps({
    "command": command,
    "cwd": str(Path.cwd()),
    "exit_status": result.returncode,
    "stdout": name + ".stdout",
    "stderr": name + ".stderr",
}, indent=2) + "\n")
print(f"{name}: exit {result.returncode}")
sys.exit(result.returncode)
