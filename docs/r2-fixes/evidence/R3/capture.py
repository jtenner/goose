#!/usr/bin/env python3
"""Save a functional command's stdout, stderr, and exit status."""
import json
from pathlib import Path
import subprocess
import sys

out = Path(__file__).resolve().parent
name, *argv = sys.argv[1:]
with (out / f"{name}.stdout").open("w") as stdout, (out / f"{name}.stderr").open("w") as stderr:
    result = subprocess.run(argv, stdout=stdout, stderr=stderr)
(out / f"{name}.json").write_text(json.dumps({"argv": argv, "status": result.returncode}, indent=2) + "\n")
print(f"{name}: status {result.returncode}")
raise SystemExit(result.returncode)
