import hashlib
import json
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[4]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
paths = subprocess.check_output(['git', 'ls-files', 'src', 'third_party', 'cmake', 'CMakeLists.txt'], cwd=root).decode().splitlines()
data = {'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root).decode().strip(),
        'source_hashes': {p: sha(root / p) for p in paths},
        'binary_sha256': sha(root / 'build-r2-fix/goose'),
        'cache_sha256': sha(root / 'build-r2-fix/CMakeCache.txt'),
        'build_ninja_sha256': sha(root / 'build-r2-fix/build.ninja'),
        'version_header': (root / 'build-r2-fix/version/goose_version.h').read_text(),
        'diff': subprocess.check_output(['git', 'diff', '--', 'src', 'third_party', 'cmake', 'CMakeLists.txt'], cwd=root).decode()}
Path(__file__).with_name(sys.argv[1] + '-provenance.json').write_text(json.dumps(data, indent=2) + '\n')
print(sys.argv[1], data['head'], data['binary_sha256'])
