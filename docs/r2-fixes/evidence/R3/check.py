#!/usr/bin/env python3
"""Capture R3 functional checks without performance measurements."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "test"))
import run_tests as suite


def run(exe, phase, area=False):
    records = []
    env = dict(os.environ, GOOSE_HOME=str(ROOT / "build" / "goose-home"))
    positives = [ROOT / "test" / "typing" / (name + ".goose") for name in (
        "block_untyped_reference", "block_it_reference", "block_mixed_reference",
        "block_reference_controls")]
    negatives = [ROOT / "test" / "errors_tc" / (name + ".goose") for name in (
        "block_untyped_reference_const", "block_untyped_reference_branch",
        "block_typed_reference_copy")]
    cases = []
    if area:
        for category in ("typing", "storage"):
            for path in sorted((ROOT / "test" / category).glob("*.goose")):
                cases.append((path, ["--roundtrip", "--check"], None))
        for path in sorted((ROOT / "test" / "errors_tc").glob("*.goose")):
            if "block" in path.stem or "untyped" in path.stem:
                cases.append((path, ["--check"], None))
    else:
        for path in positives:
            for level in (0, 2):
                cases.append((path, [f"-O{level}"],
                              (ROOT / "test" / "expected" / (path.stem + ".out")).read_text()))
        for path in negatives:
            cases.append((path, ["--check"], None))
    for index, (path, flags, expected_out) in enumerate(cases):
        argv = [str(exe), *flags, str(path)]
        result = subprocess.run(argv, capture_output=True, text=True, env=env)
        markers = suite.error_markers(path)
        if markers:
            desired = (result.returncode == 1 and "parsed ok:" in result.stderr and
                       all(marker in result.stderr for marker in markers))
        else:
            warnings = [m.groups() for m in suite.re.finditer(
                r"^([^\n]*): warning: ([^\n]*)$", result.stderr, suite.re.M)]
            missing, extra = suite.unmatched_warnings(suite.warning_markers(path), warnings)
            desired = (result.returncode == 0 and not missing and not extra and
                       (expected_out is None or result.stdout == expected_out))
        baseline_failure = (path.stem != "block_reference_controls" and
                            path.stem in {"block_untyped_reference", "block_it_reference",
                                          "block_mixed_reference", "block_untyped_reference_const"})
        passed = desired
        if phase == "master" and baseline_failure:
            passed = (result.returncode == 1 and result.stdout == "" and
                      "xs is not fixed-size and is not copied implicitly" in result.stderr)
        stem = f"{phase}-{index:03d}-{path.stem}"
        if not area:
            (OUT / f"{stem}.stdout").write_text(result.stdout)
            (OUT / f"{stem}.stderr").write_text(result.stderr)
        records.append({"case": str(path.relative_to(ROOT)), "argv": argv,
                        "status": result.returncode, "desired_behavior": desired,
                        "assertion_passed": passed, "stdout": f"{stem}.stdout",
                        "stderr": f"{stem}.stderr"})
        if area:
            records[-1].update(stdout_text=result.stdout, stderr_text=result.stderr)
        if not passed:
            print("FAIL", path.name, flags, "status", result.returncode)
            print(result.stdout, result.stderr)
    failures = sum(not r["assertion_passed"] for r in records)
    report = {"phase": phase, "checks": len(records), "failures": failures,
              "binary_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
              "cases": records}
    (OUT / f"{phase}-results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{phase}: {len(records)} checks, {failures} failures")
    return bool(failures)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--area", action="store_true")
    args = parser.parse_args()
    raise SystemExit(run(args.exe.resolve(), args.phase, args.area))
