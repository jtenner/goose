#!/usr/bin/env python3
"""Capture a focused command without measuring its runtime."""
import json
from pathlib import Path
import shlex
import subprocess
import sys

label = sys.argv[1]
command = sys.argv[2:]
logs = Path(__file__).resolve().parent / "logs"
logs.mkdir(exist_ok=True)
proc = subprocess.run(command, capture_output=True)
(logs / (label + ".stdout")).write_bytes(proc.stdout)
(logs / (label + ".stderr")).write_bytes(proc.stderr)
(logs / (label + ".json")).write_text(json.dumps({
    "cwd": str(Path.cwd()), "argv": command,
    "command": shlex.join(command), "exit_status": proc.returncode,
}, indent=2) + "\n")
print(label + ": exit " + str(proc.returncode))
if proc.stdout:
    print(proc.stdout.decode(errors="replace"), end="")
if proc.stderr:
    print(proc.stderr.decode(errors="replace"), end="", file=sys.stderr)
sys.exit(proc.returncode)
