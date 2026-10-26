#!/usr/bin/env python3
"""Run normal regression fixtures and save exact JIT results, without timing."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[4]
label, *names = sys.argv[1:]
exe = root / "build/goose"
if names[:1] == ["--exe"]:
    exe = Path(names[1]).resolve()
    names = names[2:]
results = []
for name in names:
    matches = list((root / "test").glob(f"*/{name}.goose"))
    assert len(matches) == 1, matches
    fixture = matches[0]
    expected = (root / f"test/expected/{name}.out").read_text()
    for level in ("0", "2"):
        command = [str(exe), str(fixture), f"-O{level}"]
        run = subprocess.run(command, text=True, capture_output=True)
        results.append(dict(name=name, level=level, command=command,
                            returncode=run.returncode, stdout=run.stdout,
                            stderr=run.stderr, expected=expected,
                            passed=run.returncode == 0 and run.stdout == expected))
        print(f"{name} O{level}: exit {run.returncode}; {'PASS' if results[-1]['passed'] else 'FAIL'}")
report = dict(binary_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),
              passed=sum(r['passed'] for r in results), total=len(results), runs=results)
Path(__file__).with_name(f"{label}.json").write_text(json.dumps(report, indent=2) + "\n")
sys.exit(0 if report['passed'] == report['total'] else 1)
