#!/usr/bin/env python3
"""Freeze compiler source, configuration, command and binary identities."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
root=Path(__file__).resolve().parents[4]
out=Path(__file__).resolve().parent
name, executable=sys.argv[1:]
def git(*args): return subprocess.check_output(['git',*args],cwd=root).decode().strip()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
exe=(root/executable).resolve(strict=True)
paths=['src/ast.h','src/typecheck.h','src/typecheck_flow.h','src/typecheck_exprs.h']
data={'head':git('rev-parse','HEAD'),'baseline':'67ad0726167292029f3dce9c28e370db48e625cc',
      'branch':git('branch','--show-current'),'executable':str(exe),'binary_sha256':sha(exe),
      'source_sha256':{p:sha(root/p) for p in paths},
      'product_diff':git('diff','HEAD','--','src','CMakeLists.txt','cmake','third_party'),
      'source_trees':{p:git('rev-parse','HEAD:'+p) for p in ('src','cmake','third_party')},
      'cache_sha256':sha(root/'build/CMakeCache.txt'),
      'version_header':(root/'build/version/goose_version.h').read_text()}
(out/(name+'.json')).write_text(json.dumps(data,indent=2)+'\n')
(out/(name+'-CMakeCache.txt')).write_bytes((root/'build/CMakeCache.txt').read_bytes())
(out/(name+'-build-commands.txt')).write_bytes(subprocess.check_output(['ninja','-C','build','-t','commands','goose'],cwd=root))
print(name+': '+data['binary_sha256'])
