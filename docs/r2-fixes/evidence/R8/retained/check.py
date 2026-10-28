#!/usr/bin/env python3
"""Run only the three R8 cases. Exit 1 if any valid case fails."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goose", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    args = parser.parse_args()
    goose = args.goose.resolve(strict=True)
    evidence = args.evidence_dir.resolve()
    evidence.mkdir(parents=True, exist_ok=True)
    fixtures = Path(__file__).resolve().parent / "fixtures"
    cases = [
        ("u64_branch_argument", "18446744073709551615\n"),
        ("u64_branch_binding_control", "18446744073709551615\n"),
        ("u64_unsigned_argument_control", "18446744073709551614\n"),
    ]
    before = hashlib.sha256(goose.read_bytes()).hexdigest()
    records = []
    for name, output in cases:
        fixture = fixtures / (name + ".goose")
        for mode in ("check", "run"):
            command = [str(goose), mode, str(fixture), "-O0"]
            run = subprocess.run(command, capture_output=True, text=True, check=False)
            expected = output if mode == "run" else ""
            # The compiler writes normal parse/type-check status to stderr.
            passed = run.returncode == 0 and run.stdout == expected
            finding_diagnostic = (
                name == "u64_branch_argument"
                and run.returncode == 1
                and "branches have mismatched types: u64 vs i64" in run.stderr
            )
            record = {
                "name": name,
                "mode": mode,
                "command": command,
                "cwd": str(Path.cwd()),
                "fixture_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
                "expected_exit_status": 0,
                "expected_stdout": expected,
                "stderr_policy": "Allow normal compiler status; retain all stderr.",
                "exit_status": run.returncode,
                "stdout": run.stdout,
                "stderr": run.stderr,
                "passed": passed,
                "finding_diagnostic": finding_diagnostic,
            }
            stem = name + "-" + mode
            (evidence / (stem + ".json")).write_text(json.dumps(record, indent=2) + "\n")
            (evidence / (stem + ".stdout")).write_text(run.stdout)
            (evidence / (stem + ".stderr")).write_text(run.stderr)
            records.append(record)
            print(f"{stem}: exit {run.returncode}; {'PASS' if passed else 'FAIL'}")
            if not passed:
                print((run.stdout + run.stderr).rstrip())
    after = hashlib.sha256(goose.read_bytes()).hexdigest()
    summary = {
        "compiler": str(goose),
        "compiler_sha256_before": before,
        "compiler_sha256_after": after,
        "compiler_unchanged": before == after,
        "r8_confirmed": (
            before == after
            and all(r["finding_diagnostic"] for r in records if r["name"] == "u64_branch_argument")
            and all(r["passed"] for r in records if r["name"] != "u64_branch_argument")
        ),
        "records": records,
    }
    (evidence / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    return int(before != after or any(not r["passed"] for r in records))


if __name__ == "__main__":
    raise SystemExit(main())
