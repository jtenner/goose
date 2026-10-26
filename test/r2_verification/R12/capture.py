#!/usr/bin/env python3
"""Run one command and retain its output and exit status. No timing data."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parent
name, *command = sys.argv[1:]
evidence = root / "evidence"
evidence.mkdir(exist_ok=True)
record = {"command": command, "cwd": str(Path.cwd())}
exe = Path(command[0])
if exe.is_file():
    record["executable_sha256"] = hashlib.sha256(exe.read_bytes()).hexdigest()
with (evidence / (name + ".stdout")).open("wb") as out:
    with (evidence / (name + ".stderr")).open("wb") as err:
        try:
            result = subprocess.run(command, stdout=out, stderr=err)
            record["exit_status"] = result.returncode
        except OSError as error:
            err.write((str(error) + "\n").encode())
            record["exit_status"] = 127
(evidence / (name + ".json")).write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record), flush=True)
raise SystemExit(record["exit_status"])
