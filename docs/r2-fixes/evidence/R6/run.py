#!/usr/bin/env python3
"""Capture R6 validation commands without timing or benchmark data."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
BASELINE = "3ef85aa33971632971c80665f4b3dca7d4131dbc"


def capture(name, command):
    stdout = EVIDENCE / (name + ".stdout")
    stderr = EVIDENCE / (name + ".stderr")
    with stdout.open("w") as out, stderr.open("w") as err:
        result = subprocess.run(command, cwd=ROOT, stdout=out, stderr=err, text=True)
    result.stdout = stdout.read_text()
    result.stderr = stderr.read_text()
    record = dict(command=command, cwd=str(ROOT), status=result.returncode)
    (EVIDENCE / (name + ".json")).write_text(json.dumps(record, indent=2) + "\n")
    print(f"{name}: status {result.returncode}", flush=True)
    return result


def focused(label):
    exe = str(ROOT / "build-r6/goose")
    records = []
    sources = [*sorted((ROOT / "test/typing").glob("*while*.goose")),
               *sorted((ROOT / "test/errors_tc").glob("*while*.goose")),
               ROOT / "test/typing/break_exit_flow.goose",
               ROOT / "test/typing/optional_call_flow.goose",
               ROOT / "test/typing/flow_scope_projection.goose",
               ROOT / "test/typing/global_optional_flow.goose"]
    for source in sources:
        negative = source.parent.name == "errors_tc"
        result = capture(f"{label}-{source.stem}-check",
                         [exe, "check", str(source), "-O0"])
        markers = [line.removeprefix("// error: ") for line in
                   source.read_text().splitlines() if line.startswith("// error: ")]
        ok = (result.returncode == 1 and all(m in result.stderr for m in markers)) if negative else result.returncode == 0
        records.append(dict(source=str(source.relative_to(ROOT)), action="check", passed=ok))
        if negative or result.returncode:
            continue
        for opt in ("-O0", "-O2"):
            result = capture(f"{label}-{source.stem}-run-{opt[1:]}",
                             [exe, "run", str(source), opt])
            expected = (ROOT / "test/expected" / (source.stem + ".out")).read_text()
            records.append(dict(source=str(source.relative_to(ROOT)), action=opt,
                                passed=result.returncode == 0 and result.stdout == expected))
    (EVIDENCE / (label + "-focused.json")).write_text(json.dumps(records, indent=2) + "\n")
    failed = [r for r in records if not r["passed"]]
    print(f"{label}: {len(records) - len(failed)} passed; {len(failed)} failed", flush=True)
    return bool(failed)


def provenance(label):
    paths = subprocess.check_output(
        ["git", "ls-files", "src", "cmake", "CMakeLists.txt", "third_party"],
        cwd=ROOT, text=True).splitlines()
    paths += ["build-r6/goose", "build-r6/CMakeCache.txt",
              "build-r6/build.ninja", "build-r6/version/goose_version.h"]
    record = dict(
        head=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        baseline=BASELINE,
        current_master=subprocess.check_output(["git", "rev-parse", "master"], cwd=ROOT, text=True).strip(),
        product_diff=subprocess.check_output(
            ["git", "diff", BASELINE, "--", "src", "cmake", "CMakeLists.txt", "third_party"],
            cwd=ROOT, text=True),
        sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in paths})
    (EVIDENCE / (label + "-provenance.json")).write_text(json.dumps(record, indent=2) + "\n")
    print(f"{label}: compiler SHA-256 {record['sha256']['build-r6/goose']}")


if __name__ == "__main__":
    if sys.argv[1] == "focused":
        raise SystemExit(focused(sys.argv[2]))
    if sys.argv[1] == "provenance":
        provenance(sys.argv[2])
        raise SystemExit(0)
    result = capture(sys.argv[1], sys.argv[2:])
    raise SystemExit(result.returncode)
