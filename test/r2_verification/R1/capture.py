#!/usr/bin/env python3
"""Run one verification command and retain its streams and exit status."""
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs/r2-verification/evidence/R1"


def capture(name, argv):
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(argv, cwd=ROOT, capture_output=True)
    (EVIDENCE / f"{name}.stdout").write_bytes(result.stdout)
    (EVIDENCE / f"{name}.stderr").write_bytes(result.stderr)
    record = {"cwd": str(ROOT), "argv": argv, "exit_status": result.returncode}
    (EVIDENCE / f"{name}.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps(record), flush=True)
    return result


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: capture.py NAME COMMAND [ARG ...]")
    raise SystemExit(capture(sys.argv[1], sys.argv[2:]).returncode)
