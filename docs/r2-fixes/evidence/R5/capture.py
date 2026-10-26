import hashlib, json, pathlib, subprocess, sys
root = pathlib.Path.cwd()
ev = root / 'docs/r2-fixes/evidence/R5'
name, *cmd = sys.argv[1:]
r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
for stream in ('stdout', 'stderr'):
    (ev / f'{name}.{stream}').write_bytes(getattr(r, stream))
record = {'command': cmd, 'cwd': str(root), 'exit_status': r.returncode,
          'source_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip(),
          'product_diff_sha256': hashlib.sha256(subprocess.check_output(['git', 'diff', 'HEAD', '--', 'src', 'third_party', 'cmake', 'CMakeLists.txt'])).hexdigest()}
record['test_sha256'] = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (pathlib.Path('test/extern_mixed_abi.py'), pathlib.Path('test/extern_mixed_abi.c'))}
for binary in ('build-r5/goose', 'build-r5/tcc/tcc'):
    p = root / binary
    if p.exists(): record[binary + '_sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
(ev / f'{name}.json').write_text(json.dumps(record, indent=2) + '\n')
print(name, 'exit', r.returncode, flush=True)
print(r.stdout.decode(errors='replace')[-5000:], flush=True)
print(r.stderr.decode(errors='replace')[-3000:], file=sys.stderr, flush=True)
sys.exit(r.returncode)
