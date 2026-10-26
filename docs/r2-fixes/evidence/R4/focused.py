#!/usr/bin/env python3
"""Run R4 and nearby array-join fixtures; save each command's evidence."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

repo = Path(__file__).resolve().parents[4]
evidence = Path(__file__).resolve().parent
label = sys.argv[1]
baseline = label == "baseline"
exe = repo / "build/goose"
positive = [
    "block_generic_slice_join", "block_generic_slice_join_controls",
    "branch_slice_joins", "branch_reference_parameters",
    "empty_array_branch_args", "empty_array_slice_args", "slice_destinations",
]
negative = sorted((repo / "test/errors_tc").glob("branch_join_arrays*.goose"))
negative.append(repo / "test/errors_tc/block_generic_array_join.goose")
records = []


def run(path, args, expected_code, expected_stdout=None, diagnostic=None):
    name = f"{label}-{path.stem}-{len(records):02d}"
    command = [str(exe), str(path), *args]
    result = subprocess.run(command, cwd=repo, capture_output=True)
    out, err = result.stdout.decode(), result.stderr.decode()
    (evidence / (name + ".stdout")).write_bytes(result.stdout)
    (evidence / (name + ".stderr")).write_bytes(result.stderr)
    ok = result.returncode == expected_code
    if expected_stdout is not None:
        ok = ok and out == expected_stdout
    if diagnostic:
        ok = ok and diagnostic in err and "parsed ok:" in out + err
    if expected_code == 0:
        warnings = re.findall(r"^.*?: warning: (.*)$", err, re.M)
        markers = re.findall(r"^// warning: (.+)$", path.read_text(), re.M)
        ok = ok and "error:" not in err and len(warnings) == len(markers)
        ok = ok and all(sum(marker in warning for warning in warnings) == 1
                        for marker in markers)
    records.append({"command": command, "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "expected_exit_status": expected_code, "expected_stdout": expected_stdout,
                    "required_diagnostic": diagnostic, "exit_status": result.returncode,
                    "stdout": name + ".stdout", "stderr": name + ".stderr", "passed": ok})
    print(f"{'PASS' if ok else 'FAIL'} {path.name} {' '.join(args)} (exit {result.returncode})")


for name in positive:
    path = repo / "test/typing" / (name + ".goose")
    if baseline and name == "block_generic_slice_join":
        run(path, ["--roundtrip", "--check"], 1, "",
            "branches have mismatched types: i64[2] vs i64[3]")
        for level in ("0", "2"):
            run(path, ["-O" + level], 1, "",
                "branches have mismatched types: i64[2] vs i64[3]")
        continue
    run(path, ["--roundtrip", "--check"], 0)
    want = (repo / "test/expected" / (name + ".out")).read_text()
    for level in ("0", "2"):
        run(path, ["-O" + level], 0, want)
for path in negative:
    markers = re.findall(r"^// error: (.+)$", path.read_text(), re.M)
    assert len(markers) == 1, path
    run(path, ["--check"], 1, "", markers[0])

summary = {"compiler_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
           "checks": len(records), "passed": sum(r["passed"] for r in records),
           "failed": sum(not r["passed"] for r in records), "records": records}
(evidence / (label + "-focused.json")).write_text(json.dumps(summary, indent=2) + "\n")
print(f"checks {summary['checks']}; passed {summary['passed']}; failed {summary['failed']}")
sys.exit(bool(summary["failed"]))
