"""Check each positive fixture section on its own, including controls."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
root = Path(__file__).resolve().parents[4]
ev = Path(__file__).resolve().parent
phase = sys.argv[1]
source = (root / 'test/typing/struct_infer_flow.goose').read_text()
header, body = source.split('fn main() {', 1)
body = body.rsplit('}', 1)[0]
sections = body.strip('\n').split('\n\n')
names = ['named', 'positional', 'ordered', 'nested', 'default', 'controls']
outputs = ['12\n', '23\n', '344\n', '45\n', '567\n', '67\n78\n']
assert len(sections) == len(names)
results=[]
for name, section, output in zip(names, sections, outputs):
 path = ev / ('variant-' + name + '.goose')
 path.write_text(header + 'fn main() {\n' + section + '\n}\n')
 for level in ('0','2'):
  cmd = [str(root / 'build-r2-fix/goose'), str(path.relative_to(root)), '-O'+level]
  p=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
  label=f'{phase}-variant-{name}-O{level}'
  (ev/(label+'.stdout')).write_text(p.stdout)
  (ev/(label+'.stderr')).write_text(p.stderr)
  passed = p.returncode==0 and p.stdout==output
  results.append(dict(name=name,level=level,command=cmd,exit=p.returncode,stdout=p.stdout,stderr=p.stderr,expected_stdout=output,passed=passed,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
  print(label, 'PASS' if passed else 'FAIL', 'exit',p.returncode)
record=dict(results=results,passed=sum(r['passed'] for r in results),failed=sum(not r['passed'] for r in results),compiler_sha256=hashlib.sha256((root/'build-r2-fix/goose').read_bytes()).hexdigest())
(ev/(phase+'-variants.json')).write_text(json.dumps(record,indent=2)+'\n')
sys.exit(bool(record['failed']))
