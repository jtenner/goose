#!/usr/bin/env python3
"""Build the unchanged R2 baseline and retain command/provenance evidence."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / 'docs/r2-verification/evidence/R2'
BASELINE = '3ef85aa33971632971c80665f4b3dca7d4131dbc'
PRODUCT = ['CMakeLists.txt', 'cmake', 'src', 'third_party']


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def source_identity():
    dirty = git('status', '--porcelain=v1', '--untracked-files=all', '--', *PRODUCT)
    if dirty:
        raise RuntimeError('Product source differs: ' + dirty)
    subprocess.run(['git', 'diff', '--exit-code', BASELINE, '--', *PRODUCT], cwd=ROOT, check=True)
    files = git('ls-files', '--', *PRODUCT).splitlines()
    return {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files}


def main():
    assert git('rev-parse', 'HEAD') == BASELINE
    assert git('rev-parse', 'master') == BASELINE
    assert not (ROOT / 'build-r2-verify').exists(), 'Use a fresh build directory'
    before = source_identity()
    (EVIDENCE / 'source-sha256.json').write_text(json.dumps(before, indent=2) + '\n')
    commands = [
        ['cmake', '-S', '.', '-B', 'build-r2-verify', '-G', 'Ninja',
         '-DCMAKE_BUILD_TYPE=Debug', '-DGOOSE_BUILTIN_LIBS=',
         '-DCMAKE_CXX_FLAGS_DEBUG=-O0 -g0', '-DCMAKE_C_FLAGS_DEBUG=-O0 -g0'],
        ['cmake', '--build', 'build-r2-verify', '-j', '1'],
    ]
    records = []
    for name, command in zip(['configure', 'build'], commands):
        with (EVIDENCE / (name + '.stdout')).open('wb') as out, (EVIDENCE / (name + '.stderr')).open('wb') as err:
            result = subprocess.run(command, cwd=ROOT, stdout=out, stderr=err)
        records.append({'command': command, 'cwd': str(ROOT), 'exit': result.returncode,
                        'stdout': name + '.stdout', 'stderr': name + '.stderr'})
        (EVIDENCE / 'build-results.json').write_text(json.dumps(records, indent=2) + '\n')
        print(name + ': exit=' + str(result.returncode), flush=True)
        if result.returncode:
            return result.returncode
    assert source_identity() == before
    binary = ROOT / 'build-r2-verify/goose'
    provenance = {
        'baseline': BASELINE, 'source_tree': git('rev-parse', BASELINE + '^{tree}'),
        'branch': git('branch', '--show-current'), 'binary': str(binary),
        'sha256': hashlib.sha256(binary.read_bytes()).hexdigest(),
        'product_diff_from_baseline': '', 'product_status': '',
        'source_hashes_unchanged_after_build': True,
        'tool_resolution': {t: shutil.which(t) for t in ['cmake', 'ninja', 'c++', 'cc', 'python3']},
    }
    (EVIDENCE / 'provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
    shutil.copyfile(ROOT / 'build-r2-verify/CMakeCache.txt', EVIDENCE / 'CMakeCache.txt')
    shutil.copyfile(ROOT / 'build-r2-verify/version/goose_version.h', EVIDENCE / 'goose_version.h')
    print(json.dumps(provenance, indent=2), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
