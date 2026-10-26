#!/usr/bin/env python3
"""Check relative-reference member equality; fails while the bug is present."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

EXPECTED = [
    "same_target true",
    "same_records true",
    "different_target false",
    "different_records false",
    "same_null true",
    "self true",
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--goose", type=Path, required=True)
    parser.add_argument("--evidence-dir", type=Path)
    args = parser.parse_args()
    goose = args.goose.resolve()
    fixture = Path(__file__).with_name("relative_reference_equality.goose").resolve()
    if args.evidence_dir:
        args.evidence_dir.mkdir(parents=True, exist_ok=True)
        metadata = {
            "compiler": str(goose),
            "sha256": hashlib.sha256(goose.read_bytes()).hexdigest(),
            "fixture": str(fixture),
        }
        (args.evidence_dir / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    def run(label, command):
        proc = subprocess.run(command, text=True, capture_output=True)
        if args.evidence_dir:
            record = {"command": command, "returncode": proc.returncode,
                      "stdout": proc.stdout, "stderr": proc.stderr}
            (args.evidence_dir / f"{label}.json").write_text(json.dumps(record, indent=2) + "\n")
        return proc

    checked = run("check", [str(goose), "check", str(fixture)])
    if checked.returncode != 0:
        print("FAIL: fixture did not pass type checking", file=sys.stderr)
        print(checked.stderr, file=sys.stderr)
        return 1
    ok = True
    for level in ("O0", "O2"):
        proc = run(level, [str(goose), str(fixture), "-" + level])
        actual = proc.stdout.splitlines()
        passed = proc.returncode == 0 and actual == EXPECTED
        print(f"-{level}: exit {proc.returncode}; {'PASS' if passed else 'FAIL'}")
        if not passed:
            print("  expected: " + repr(EXPECTED))
            print("  actual:   " + repr(actual))
            if proc.returncode != 0:
                print(proc.stderr, file=sys.stderr)
        ok = ok and passed
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
