#!/usr/bin/env python3
"""Capture one verification command, without timing measurements."""
import json
from pathlib import Path
import subprocess
import sys

out = Path(__file__).resolve().parent
label, *command = sys.argv[1:]
with (out / (label + ".stdout")).open("wb") as stdout, (out / (label + ".stderr")).open("wb") as stderr:
    proc = subprocess.run(command, stdout=stdout, stderr=stderr)
record = {"command": command, "cwd": str(Path.cwd()), "exit_status": proc.returncode,
          "stdout": label + ".stdout", "stderr": label + ".stderr"}
(out / (label + ".json")).write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record), flush=True)
sys.exit(proc.returncode)
