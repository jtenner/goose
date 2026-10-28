#!/usr/bin/env python3
"""Re-run the full suite's exact lock-failing functions, without a full suite."""
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

repo = Path(__file__).resolve().parents[4]
evidence = Path(__file__).resolve().parent
sys.path.insert(0, str(repo / "test"))
import run_tests as suite

label = sys.argv[1]
pending = len(sys.argv) > 3 and sys.argv[3] == "pending"
source = repo / "test/run_tests.py"
tree = ast.parse(source.read_text(), filename=str(source))
main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
names = {"bench_declarations", "bench_runtime", "bench_compatibility"}
definitions = []


def collect(statements):
    for node in statements:
        if isinstance(node, ast.FunctionDef):
            if node.name in names:
                definitions.append(node)
        elif isinstance(node, ast.If):
            collect(node.body)
            collect(node.orelse)


collect(main.body)
assert {node.name for node in definitions} == names
exe = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else repo / "build/goose"
os.environ["GOOSE_HOME"] = str(repo / "build/goose-home")
os.environ["GOOSE_GFX_HEADLESS"] = "1"
runner = suite.Runner(exe, 1, True)
scope = dict(vars(suite), r=runner, exe=exe)
exec(compile(ast.Module(body=definitions, type_ignores=[]), str(source), "exec"), scope)

records = []
original = suite.tc.run_capture


def capture(command, *args, **kwargs):
    code, out, err = original(command, *args, **kwargs)
    stem = f"{label}-lock-command-{len(records)}"
    (evidence / (stem + ".stdout")).write_text(out)
    (evidence / (stem + ".stderr")).write_text(err)
    records.append({"command": [str(arg) for arg in command], "exit_status": code,
                    "stdout": stem + ".stdout", "stderr": stem + ".stderr"})
    return code, out, err


suite.tc.run_capture = capture
runner.section("exact full-suite lock function recheck")
selected = ("bench_declarations", "bench_runtime") if pending else (
    "bench_declarations", "bench_runtime", "bench_compatibility")
for name in selected:
    runner.show_task(scope[name])
runner.flush()
failures = [name for section, name in runner.failed]
expected = ["FAIL benchmark declarations", "FAIL benchmark runtime",
            "FAIL benchmark checksums", "FAIL benchmark thermal", "FAIL benchmark compatibility"]
if pending:
    expected = expected[:-1]
ok = failures == expected and runner.failures == len(expected)
for record in records:
    if record["exit_status"]:
        ok = ok and "shared-native benchmark lock unavailable or occupied" in (
            evidence / record["stderr"]).read_text()
result = {"suite_source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
          "compiler": str(exe), "cwd": str(Path.cwd()),
          "environment": {"clang": shutil.which("clang"), "gcc": shutil.which("gcc"),
                          "GOOSE_HOME": os.environ["GOOSE_HOME"],
                          "GOOSE_GFX_HEADLESS": os.environ["GOOSE_GFX_HEADLESS"]},
          "compiler_sha256": hashlib.sha256(exe.read_bytes()).hexdigest(),
          "functions": [ast.get_source_segment(source.read_text(), node) for node in definitions],
          "selected_functions": selected,
          "expected_failures": expected, "observed_failures": failures,
          "failure_count": runner.failures, "matches_expected_lock_failures": ok, "records": records}
(evidence / (label + "-lock-recheck.json")).write_text(json.dumps(result, indent=2) + "\n")
print(f"exact lock failure matches: {ok}; failures: {runner.failures}")
sys.exit(0 if ok else 1)
