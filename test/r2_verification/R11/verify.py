#!/usr/bin/env python3
"""Run only the five R11 cases; preserve process output and exit status."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--goose", required=True)
    args = parser.parse_args()
    compiler = Path(args.goose).resolve(strict=True)
    root = Path(__file__).resolve().parent
    cases = [
        "alias_const_enum",
        "generic_const_enum",
        "written_const_enum",
        "generic_written_const_enum",
        "alias_const_enum_nomode",
    ]
    affected = set(cases[:2])
    reason = "cannot assign through this path (const, or a read-only instantiation"
    results = []
    for name in cases:
        source = root / "fixtures" / (name + ".goose")
        command = [str(compiler), "check", str(source)]
        proc = subprocess.run(command, capture_output=True, text=True)
        (root / (name + ".check.stdout")).write_text(proc.stdout)
        (root / (name + ".check.stderr")).write_text(proc.stderr)
        result = {
            "case": name,
            "command": command,
            "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "exit_status": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "expected": "reject the payload write with the const diagnostic",
            "const_rejection": proc.returncode != 0 and reason in proc.stderr,
        }
        results.append(result)
        print(f"{name}: check exit {proc.returncode}, "
              f"const diagnostic {result['const_rejection']}")
        if name in affected and proc.returncode == 0:
            command = [str(compiler), "run", "-O0", str(source)]
            run = subprocess.run(command, capture_output=True, text=True)
            (root / (name + ".run.stdout")).write_text(run.stdout)
            (root / (name + ".run.stderr")).write_text(run.stderr)
            result["run"] = {
                "command": command,
                "exit_status": run.returncode,
                "stdout": run.stdout,
                "stderr": run.stderr,
            }
            print(f"{name}: run exit {run.returncode}, stdout {run.stdout!r}")
    confirmation = (
        all(r["exit_status"] == 0 and r.get("run", {}).get("exit_status") == 0
            and r["run"]["stdout"].strip() == "2" for r in results[:2])
        and all(r["const_rejection"] for r in results[2:])
    )
    data = {
        "compiler": str(compiler),
        "compiler_sha256": hashlib.sha256(compiler.read_bytes()).hexdigest(),
        "cases": results,
        "master_reproduces": confirmation,
        "harness_exit_status": 0 if confirmation else 1,
        "exit_status_meaning": "0 means both R11 defects and all three controls match the report",
    }
    (root / "results.json").write_text(json.dumps(data, indent=2) + "\n")
    return data["harness_exit_status"]


if __name__ == "__main__":
    raise SystemExit(main())
