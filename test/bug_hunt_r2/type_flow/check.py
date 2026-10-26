#!/usr/bin/env python3
"""Focused checks for three unfixed type-flow defects; exits 1 on regressions."""

import argparse
import json
from pathlib import Path
import subprocess


CASES = [
    ("while_false_exit", True, "expected a value of type i64, got i64?"),
    ("while_false_equality", True, "expected a value of type i64, got i64?"),
    ("if_false_exit_control", True, None),
    ("while_break_negative_control", False, "expected a value of type i64, got i64?"),
    ("break_loop_return", True, "can fall off the end without returning value(s)"),
    ("break_block_return", True, "can fall off the end without returning value(s)"),
    ("break_unreachable_suffix", True, "unknown function: unknown"),
    ("loop_return_control", True, None),
    ("u64_branch_argument", True, "branches have mismatched types: u64 vs i64"),
    ("u64_branch_binding_control", True, None),
    ("u64_unsigned_argument_control", True, None),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--goose", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path)
    args = parser.parse_args()
    goose = args.goose.resolve(strict=True)
    here = Path(__file__).resolve().parent
    if args.evidence_dir:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)
    failed = False
    records = []
    for name, valid, diagnostic in CASES:
        command = [str(goose), "check", str(here / (name + ".goose")), "-O0"]
        run = subprocess.run(command, capture_output=True, text=True, check=False)
        output = run.stdout + run.stderr
        accepted = run.returncode == 0
        pass_case = accepted == valid
        if not accepted and diagnostic:
            pass_case = pass_case and diagnostic in output
        failed = failed or not pass_case
        record = {"name": name, "command": command, "expected_valid": valid,
                  "returncode": run.returncode, "stdout": run.stdout,
                  "stderr": run.stderr, "passed": pass_case}
        records.append(record)
        if args.evidence_dir:
            (args.evidence_dir / (name + ".json")).write_text(
                json.dumps(record, indent=2) + "\n")
        print(f"{name}: expected {'accept' if valid else 'reject'}; "
              f"actual {'accept' if accepted else 'reject'}; "
              f"{'PASS' if pass_case else 'FAIL'}")
        if not pass_case:
            print(output.rstrip())
    if args.evidence_dir:
        (args.evidence_dir / "summary.json").write_text(json.dumps(records, indent=2) + "\n")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
