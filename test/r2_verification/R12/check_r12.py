#!/usr/bin/env python3
"""R12 only: require the const-write diagnostic for each alias spelling."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
args = parser.parse_args()
root = Path(__file__).resolve().parent
reason = "cannot assign through this path (const, or a read-only instantiation"
results = []
for suffix in ("forward", "reverse", "direct"):
    name = "alias_const_chain_" + suffix
    source = root / "fixtures" / (name + ".goose")
    proc = subprocess.run(
        [sys.executable, str(root / "capture.py"), name, args.goose, "check", str(source)],
        capture_output=True, text=True,
    )
    record = json.loads((root / "evidence" / (name + ".json")).read_text())
    stderr = (root / "evidence" / (name + ".stderr")).read_text()
    ok = record["exit_status"] != 0 and reason in stderr
    results.append({"case": name, "expected_const_write_rejection": ok})
    print(f"{name}: exit {record['exit_status']}; const-write rejection: {ok}")
    if proc.returncode != record["exit_status"]:
        raise RuntimeError("Capture wrapper status differs from compiler status")
(root / "evidence" / "focused_results.json").write_text(json.dumps(results, indent=2) + "\n")
raise SystemExit(0 if all(r["expected_const_write_rejection"] for r in results) else 1)
