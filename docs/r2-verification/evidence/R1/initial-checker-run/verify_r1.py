#!/usr/bin/env python3
"""Check only R1 and its two controls; retain each complete process result."""
import argparse
import hashlib
import json
from pathlib import Path

from capture import capture, EVIDENCE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goose", required=True, type=Path)
    args = parser.parse_args()
    compiler = args.goose.resolve()
    fixtures = ROOT / "test/bug_hunt_r2/types_exprs"
    cases = [
        ("equality_recheck.goose", "false\n2\n", True),
        ("equality_same_type.goose", "true\n2\n", False),
        ("equality_bound_rhs.goose", "false\n2\n", False),
    ]
    rows = []
    for name, expected, defect_case in cases:
        result = capture(Path(name).stem, [str(compiler), str(fixtures / name), "-O0"])
        stdout = result.stdout.decode()
        stderr = result.stderr.decode()
        if defect_case:
            verified = (result.returncode == 1 and stdout == "" and
                        "cannot assign to let x (§4.4)" in stderr)
        else:
            verified = result.returncode == 0 and stdout == expected and stderr == ""
        rows.append({
            "case": name,
            "source_sha256": hashlib.sha256((fixtures / name).read_bytes()).hexdigest(),
            "expected_valid_program_stdout": expected,
            "expected_valid_program_exit_status": 0,
            "observed_stdout": stdout,
            "observed_stderr": stderr,
            "observed_exit_status": result.returncode,
            "defect_case": defect_case,
            "verified_expected_defect_or_control": verified,
        })
        print(f"{name}: exit={result.returncode}; stdout={stdout!r}; "
              f"R1 defect/control verified={verified}", flush=True)
    summary = {
        "compiler": str(compiler),
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "cases": rows,
        "verdict": "CONFIRMED" if all(r["verified_expected_defect_or_control"] for r in rows)
                   else "UNEXPECTED_RESULT",
    }
    (EVIDENCE / "reproduction-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    return 0 if summary["verdict"] == "CONFIRMED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
