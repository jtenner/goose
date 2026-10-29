import sys, os, subprocess, json, difflib
from pathlib import Path
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path('/tmp/goose-pr131-diagnosis/pr131')
sys.path.insert(0,str(root/'scripts'))
import toolchain as tc
os.environ.update(ASAN_OPTIONS='detect_leaks=1:halt_on_error=1', UBSAN_OPTIONS='halt_on_error=1:print_stacktrace=1', GOOSE_HOME=str(root/'build/goose-home'))
tc.use_sanitizer_suppressions()
exe=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root/'build18/goose'
outdir=Path(sys.argv[3]).resolve() if len(sys.argv)>3 else Path('/tmp/goose-pr131-diagnosis/results')
outdir.mkdir(parents=True,exist_ok=True)
cc=tc.CC('clang','/usr/bin/clang-18','/usr/bin/clang++-18','gcc','Clang 18.1.8')
runtime=tc.GooseRuntime(exe,outdir/'runtime')
fixture=root/'test/codegen/forward_adaptation.goose'
want=(root/'test/expected/forward_adaptation.out').read_text()
(outdir/'expected.out').write_text(want)
summary=[]
for label,gopt,copt,defines,count in [('O2',2,1,[],100),('debug',2,1,['GS_DEBUG=1'],10),('O0',0,1,[],10),('native-O2',2,2,[],10)]:
    cfile=outdir/f'{label}.c'; program=outdir/label
    gen=subprocess.run([str(exe),'--stats',f'-O{gopt}','-o',str(cfile),str(fixture)],capture_output=True,text=True)
    (outdir/f'{label}.compiler.log').write_text(gen.stdout+gen.stderr)
    assert gen.returncode==0,gen.stderr
    ok,log=cc.compile(cfile,program,opt=copt,defines=defines,extra=tc.SANITIZER_FLAGS,runtime=runtime)
    (outdir/f'{label}.cc.log').write_text(log);assert ok,log
    matches=0;outputs={};errors=0
    for n in range(count):
        r=subprocess.run([str(program)],capture_output=True,text=True)
        (outdir/f'{label}.{n}.out').write_text(r.stdout)
        (outdir/f'{label}.{n}.err').write_text(r.stderr)
        outputs[r.stdout]=outputs.get(r.stdout,0)+1
        matches+=r.stdout==want
        errors+=bool(r.returncode or r.stderr)
    record=dict(label=label,runs=count,matches=matches,errors=errors,distinct_outputs=len(outputs))
    summary.append(record);print(record,flush=True)
    (outdir/f'{label}.diff').write_text(''.join(difflib.unified_diff(want.splitlines(True),next(iter(outputs)).splitlines(True),fromfile='expected',tofile='actual')))
(outdir/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
