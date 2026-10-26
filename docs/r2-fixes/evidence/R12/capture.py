import hashlib, json, pathlib, subprocess, sys
root = pathlib.Path.cwd()
label = sys.argv[1]
cmd = sys.argv[2:]
prefix = root / 'docs/r2-fixes/evidence/R12' / label
exe = root / 'build-r2-r12/goose'
record = {'command': cmd, 'cwd': str(root)}
if exe.is_file(): record['compiler_sha256'] = hashlib.sha256(exe.read_bytes()).hexdigest()
with prefix.with_suffix('.stdout').open('wb') as out, prefix.with_suffix('.stderr').open('wb') as err:
    result = subprocess.run(cmd, stdout=out, stderr=err)
record['exit_status'] = result.returncode
prefix.with_suffix('.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record))
sys.exit(result.returncode)
