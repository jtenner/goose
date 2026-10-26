#!/usr/bin/env python3
"""Run only the four R6 fixtures; retain each process result."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "docs/r2-verification/evidence/R6"
GOOSE = ROOT / "build-r2-verify/goose"
FIXTURES = ROOT / "test/bug_hunt_r2/type_flow"
DIAGNOSTIC = "expected a value of type i64, got i64?"


def main():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    records = []
    cases = [
        ("while_false_exit", "check", True, ""),
        ("while_false_equality", "check", True, ""),
        ("if_false_exit_control", "check", True, ""),
        ("while_break_negative_control", "check", False, ""),
        ("if_false_exit_control", "run", True, "1\n"),
    ]
    for name, action, valid, expected_stdout in cases:
        source = FIXTURES / (name + ".goose")
        command = [str(GOOSE), action, str(source), "-O0"]
        result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
        stem = name + "." + action
        (EVIDENCE / (stem + ".stdout")).write_text(result.stdout)
        (EVIDENCE / (stem + ".stderr")).write_text(result.stderr)
        passed = (result.returncode == 0 and result.stdout == expected_stdout) if valid else (
            result.returncode == 1 and DIAGNOSTIC in result.stderr
        )
        record = dict(
            name=name, action=action, command=command, cwd=str(ROOT),
            source=str(source.relative_to(ROOT)),
            source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            expected_valid=valid, expected_stdout=expected_stdout,
            exit_status=result.returncode, stdout=result.stdout, stderr=result.stderr,
            diagnostic_present=DIAGNOSTIC in result.stderr, passed=passed,
        )
        records.append(record)
        print(f"{stem}: exit={result.returncode}; expected behavior passes={passed}")
    (EVIDENCE / "results.json").write_text(json.dumps(records, indent=2) + "\n")
    return int(not all(record["passed"] for record in records))


if __name__ == "__main__":
    raise SystemExit(main())
