#!/usr/bin/env python3
"""Record the exact source, configuration, and compiler used by R4 checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

repo = Path(__file__).resolve().parents[4]
paths = ["src", "cmake", "CMakeLists.txt", "third_party", "stdlib", "test", "scripts"]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True)


diff = git("diff", "HEAD", "--", *paths)
assert not diff, "source differs from HEAD"
data = {
    "revision": git("rev-parse", "HEAD").strip(),
    "master": git("rev-parse", "master").strip(),
    "source_diff": diff,
    "source_blobs": git("ls-tree", "-r", "HEAD", "--", *paths),
    "compiler_sha256": hashlib.sha256((repo / "build/goose").read_bytes()).hexdigest(),
    "configuration": [line for line in (repo / "build/CMakeCache.txt").read_text().splitlines()
                      if line.startswith(("CMAKE_BUILD_TYPE:", "CMAKE_CXX_FLAGS_DEBUG:",
                                          "CMAKE_C_FLAGS_DEBUG:", "GOOSE_BUILTIN_LIBS:",
                                          "CMAKE_CXX_COMPILER:"))],
    "version_header": (repo / "build/version/goose_version.h").read_text(),
    "build_commands": git("status", "--short", "--", *paths),
}
(Path(__file__).resolve().parent / (sys.argv[1] + "-provenance.json")).write_text(
    json.dumps(data, indent=2) + "\n")
print(f"{sys.argv[1]}: revision {data['revision']}; compiler {data['compiler_sha256']}")
