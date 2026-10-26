#!/usr/bin/env python3
"""Check R11 diagnostics, scalar payload controls, and enum/alias area tests."""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

exe = Path(sys.argv[1]).resolve()
label = sys.argv[2]
root = Path(__file__).resolve().parent
records = []

def check(args, predicate, expectation):
    p = subprocess.run([str(exe), *args], text=True, capture_output=True)
    passed = predicate(p)
    records.append({"command": [str(exe), *args], "exit_status": p.returncode,
                    "stdout": p.stdout, "stderr": p.stderr,
                    "expected": expectation, "passed": passed})
    print(("PASS " if passed else "FAIL ") + " ".join(args))

for f in sorted(Path("test/errors_tc").glob("*.goose")):
    if not any(word in f.stem for word in ("const", "enum", "alias")):
        continue
    markers = re.findall(r"// error: (.+)", f.read_text())
    def rejected(p, markers=markers):
        diagnostics = []
        for line in p.stderr.splitlines():
            match = (re.match(r"^\S.*:\d+(?::\d+)?: error: (.*)$", line) or
                     re.match(r"^  (in (?:fn|thread_fn) .*) instantiated from .*:\d+$", line) or
                     re.match(r"^  candidate \S+ at .*?:\d+: (.*)$", line))
            if match:
                diagnostics.append(match[1])
            elif line.startswith("  in const for "):
                diagnostics.append(line.strip())
            elif line == "program needs exactly one global fn main()":
                diagnostics.append(line)
        return (p.returncode == 1 and "parsed ok:" in p.stderr and bool(markers)
                and all(m in "\n".join(diagnostics) for m in markers))
    check(["check", str(f)], rejected,
          {"exit_status": 1, "diagnostic_substrings": markers, "phase": "typecheck"})

for name in ("const_enum_mode", "type_aliases", "const_types"):
    f = Path("test/typing") / (name + ".goose")
    if not f.exists():
        continue
    check(["--roundtrip", "--check", str(f)],
          lambda p: p.returncode == 0 and "typechecked ok:" in p.stderr,
          {"exit_status": 0, "roundtrip": True})
    if name == "const_types":
        # This fixture uses threads; native execution belongs to the full suite.
        continue
    expected = Path("test/expected") / (name + ".out")
    if not expected.exists():
        raise SystemExit("missing expected output: " + str(expected))
    for level in ("-O0", "-O2"):
        check(["run", level, str(f)],
              lambda p, expected=expected: p.returncode == 0 and
              p.stdout.rstrip("\n") == expected.read_text().rstrip("\n"),
              {"exit_status": 0, "stdout": expected.read_text()})

failed = [r["command"][-1] for r in records if not r["passed"]]
result = {"compiler": str(exe), "compiler_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
          "checks": len(records), "passed": len(records) - len(failed),
          "failed": failed, "records": records}
(root / (label + ".json")).write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps({k: v for k, v in result.items() if k != "records"}))
sys.exit(bool(failed))
