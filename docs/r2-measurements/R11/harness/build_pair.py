"""Build one exact R2 pair. No timing workload is run by this script."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import datetime

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
SCRATCH = Path('/tmp/goose-r2-measurements-20261029')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def command(record, name, argv, cwd=None):
    with (record / (name + '.stdout')).open('wb') as out, (record / (name + '.stderr')).open('wb') as err:
        p = subprocess.run(argv, cwd=cwd, stdout=out, stderr=err)
    (record / (name + '.json')).write_text(json.dumps({'argv': argv, 'cwd': str(cwd or REPO), 'exit_status': p.returncode, 'utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}, indent=2) + '\n')
    print(name, 'exit', p.returncode, flush=True)
    if p.returncode:
        print((record / (name + '.stderr')).read_text()[-4000:], flush=True)
        raise SystemExit(p.returncode)


def main():
    item = next(x for x in json.loads((ROOT / 'manifest.json').read_text()) if x['id'] == sys.argv[1])
    record = ROOT / item['id']
    (record / 'product.diff').write_bytes(subprocess.check_output(['git', 'diff', item['baseline'], item['head'], '--', 'src', 'third_party'], cwd=REPO))
    identities = {}
    for side, revision in [('A', item['baseline']), ('B', item['head'])]:
        source = SCRATCH / item['id'] / side
        source.mkdir(parents=True, exist_ok=False)
        raw = subprocess.check_output(['git', 'archive', '--format=tar', revision], cwd=REPO)
        with tarfile.open(fileobj=io.BytesIO(raw)) as archive:
            archive.extractall(source, filter='data')
        build = source / 'build-measure'
        args = ['cmake', '-S', str(source), '-B', str(build), '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release', '-DCMAKE_C_COMPILER=/usr/bin/clang-19', '-DCMAKE_CXX_COMPILER=/usr/bin/clang++-19', '-DCMAKE_C_FLAGS_RELEASE=-O2 -DNDEBUG', '-DCMAKE_CXX_FLAGS_RELEASE=-O2 -DNDEBUG', '-DGOOSE_BUILTIN_LIBS=', '-DGOOSE_VERSION=r2-measurement']
        command(record, side + '-configure', args)
        command(record, side + '-build', ['cmake', '--build', str(build), '-j', '1'])
        binary = build / 'goose'
        identities[side] = {'commit': revision, 'tree': subprocess.check_output(['git', 'rev-parse', revision + '^{tree}'], cwd=REPO, text=True).strip(), 'archive_sha256': hashlib.sha256(raw).hexdigest(), 'source': str(source), 'binary': str(binary), 'binary_sha256': sha(binary), 'binary_bytes': binary.stat().st_size, 'cmake_cache_sha256': sha(build / 'CMakeCache.txt')}
        (record / (side + '-CMakeCache.txt')).write_bytes((build / 'CMakeCache.txt').read_bytes())
        command(record, side + '-size', ['/usr/bin/size', str(binary)])
        (record / 'builds.json').write_text(json.dumps(identities, indent=2) + '\n')
    command(record, 'compiler-version', ['/usr/bin/clang++-19', '--version'])
    print(item['id'], 'matched builds complete', flush=True)


if __name__ == '__main__':
    main()
