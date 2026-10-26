#!/usr/bin/env python3
"""Verify only R4 and its focused controls; exit 0 when all observations match."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parent
compiler = Path(args.goose).resolve()
compiler_hash = hashlib.sha256(compiler.read_bytes()).hexdigest()
known_error = b"branches have mismatched types: i64[2] vs i64[3]"
cases = [
    ("block_generic_slice", True),
    ("block_concrete_slice", False),
    ("block_generic_explicit_slices", False),
]
results = []
for name, defect in cases:
    source = root / (name + ".goose")
    command = [str(compiler), str(source), "-O0"]
    proc = subprocess.run(command, capture_output=True)
    (root / (name + ".stdout")).write_bytes(proc.stdout)
    (root / (name + ".stderr")).write_bytes(proc.stderr)
    matches = (proc.returncode == 1 and proc.stdout == b"" and known_error in proc.stderr) if defect else (proc.returncode == 0 and proc.stdout == b"2\n" and b"error:" not in proc.stderr)
    row = {"case": name, "command": command, "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
           "expected_correct_stdout": "2\n", "expected_correct_exit_status": 0,
           "exit_status": proc.returncode, "stdout": name + ".stdout", "stderr": name + ".stderr",
           "role": "reported defect" if defect else "control", "observation_matches": matches}
    results.append(row)
    print(f"{name}: exit={proc.returncode}, stdout={proc.stdout!r}, expected observation={'PASS' if matches else 'FAIL'}")
    if proc.stderr:
        print(proc.stderr.decode(), end="")
if hashlib.sha256(compiler.read_bytes()).hexdigest() != compiler_hash:
    raise SystemExit("Compiler changed during checks")
(root / "results.json").write_text(json.dumps({"compiler_sha256": compiler_hash, "cases": results}, indent=2) + "\n")
raise SystemExit(0 if all(r["observation_matches"] for r in results) else 1)
