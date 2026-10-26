#!/usr/bin/env python3
"""Run only R3 and its two assigned controls; assert the reported defect."""
import argparse
import json
from pathlib import Path
import shlex
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("--goose", required=True)
args = parser.parse_args()
compiler = Path(args.goose).resolve()
root = Path(__file__).resolve().parent
logs = root / "logs"
expected_error = "xs is not fixed-size and is not copied implicitly"
results = []
for name in ("block_untyped", "block_typed", "named_untyped"):
    command = [str(compiler), str(root / "fixtures" / (name + ".goose")), "-O0"]
    proc = subprocess.run(command, capture_output=True)
    (logs / (name + ".stdout")).write_bytes(proc.stdout)
    (logs / (name + ".stderr")).write_bytes(proc.stderr)
    if name == "block_untyped":
        passed = proc.returncode == 1 and proc.stdout == b"" and expected_error.encode() in proc.stderr
        assertion = "exit 1, empty stdout, and the specific non-fixed xs copy diagnostic"
    else:
        passed = proc.returncode == 0 and proc.stdout == b"3\n" and b"typechecked ok:" in proc.stderr and b"error:" not in proc.stderr
        assertion = "exit 0, stdout exactly 3 followed by newline, normal typecheck progress and no error diagnostic"
    result = {"case": name, "cwd": str(Path.cwd()), "argv": command,
              "command": shlex.join(command), "exit_status": proc.returncode,
              "stdout": proc.stdout.decode(errors="replace"),
              "stderr": proc.stderr.decode(errors="replace"),
              "assertion": assertion, "assertion_passed": passed}
    (logs / (name + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    results.append(result)
    print(name + ": exit " + str(proc.returncode) + ", stdout " + repr(result["stdout"]) +
          ", assertion " + ("PASS" if passed else "FAIL"))
    if proc.stderr:
        print(result["stderr"], end="")
confirmed = all(result["assertion_passed"] for result in results)
(root / "results.json").write_text(json.dumps({"verdict": "CONFIRMED" if confirmed else "UNEXPECTED_RESULT",
                                             "cases": results}, indent=2) + "\n")
print("R3: " + ("CONFIRMED" if confirmed else "UNEXPECTED_RESULT"))
raise SystemExit(0 if confirmed else 1)
