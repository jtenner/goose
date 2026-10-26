#!/usr/bin/env python3
"""Run one verification command and preserve its complete result; no timing."""
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[3]
label, *command = sys.argv[1:]
log = Path(__file__).resolve().parent / "logs"
log.mkdir(exist_ok=True)
try:
    result = subprocess.run(command, cwd=root, capture_output=True, text=True)
    stdout, stderr, status = result.stdout, result.stderr, result.returncode
except OSError as error:
    stdout, stderr, status = "", str(error) + "\n", 127
(log / (label + ".stdout")).write_text(stdout)
(log / (label + ".stderr")).write_text(stderr)
(log / (label + ".json")).write_text(json.dumps({
    "cwd": str(root), "command": command, "exit_status": status,
    "stdout": stdout, "stderr": stderr,
}, indent=2) + "\n")
print(f"{label}: exit {status}")
print(stdout, end="")
print(stderr, end="", file=sys.stderr)
sys.exit(status if status >= 0 else 128 - status)
