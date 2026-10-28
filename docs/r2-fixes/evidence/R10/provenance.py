#!/usr/bin/env python3
"""Record the frozen compiler and source used for correctness checks."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

p = Path(__file__).resolve().parent
b = Path('build-r2-r10')
sha = lambda f: hashlib.sha256(f.read_bytes()).hexdigest()
r = {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
     'tree': subprocess.check_output(['git', 'rev-parse', 'HEAD^{tree}'], text=True).strip(),
     'product_diff': subprocess.check_output(['git', 'diff', 'HEAD', '--', 'src', 'third_party', 'CMakeLists.txt', 'cmake'], text=True),
     'compiler_sha256': sha(b / 'goose'), 'baseline_compiler_sha256': sha(b / 'baseline-goose'),
     'cache_sha256': sha(b / 'CMakeCache.txt'), 'build_ninja_sha256': sha(b / 'build.ninja'),
     'version_header': (b / 'version/goose_version.h').read_text(),
     'source_hashes': {str(f): sha(f) for f in sorted(Path('src').rglob('*')) if f.is_file()},
     'test_hashes': {str(f): sha(f) for f in sorted(Path('test').rglob('*')) if f.is_file() and '__pycache__' not in str(f)},
     'compile_commands': subprocess.check_output(['ninja', '-C', str(b), '-t', 'commands'], text=True)}
(p / (sys.argv[1] + '.json')).write_text(json.dumps(r, indent=2) + '\n')
print(r['head'], r['compiler_sha256'], 'product_diff_empty', not r['product_diff'])
