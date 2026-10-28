import hashlib, json, pathlib, subprocess, sys
root = pathlib.Path.cwd()
ev = root / 'docs/r2-fixes/evidence/R5'
name, *cmd = sys.argv[1:]
with (ev / f'{name}.stdout').open('wb') as out, (ev / f'{name}.stderr').open('wb') as err:
    r = subprocess.run(cmd, stdout=out, stderr=err)
record = {'command': cmd, 'cwd': str(root), 'exit_status': r.returncode,
          'source_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
          'product_diff_sha256': hashlib.sha256(subprocess.check_output(['git', 'diff', 'HEAD', '--', 'src', 'third_party', 'cmake', 'CMakeLists.txt'])).hexdigest()}
record['test_sha256'] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (pathlib.Path('test/extern_mixed_abi.py'), pathlib.Path('test/extern_mixed_abi.c'), pathlib.Path('test/extern_mixed_abi_types.h'), pathlib.Path('test/run_tests.py'))}
for binary in ('build-r5/goose', 'build-r5/tcc/tcc'):
    p = root / binary
    if p.exists(): record[binary + '_sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
(ev / f'{name}.json').write_text(json.dumps(record, indent=2) + '\n')
print(name, 'exit', r.returncode, flush=True)
print((ev / f'{name}.stdout').read_text(errors='replace')[-5000:], flush=True)
print((ev / f'{name}.stderr').read_text(errors='replace')[-3000:], file=sys.stderr, flush=True)
sys.exit(r.returncode)
