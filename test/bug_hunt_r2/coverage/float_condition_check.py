from pathlib import Path
import subprocess,json,math
root=Path.cwd(); out=Path('/tmp/goose-r2-tinycc'); exe=root/'build-hunt-r2/goose'
src=[]; expected=[]
ops=['==','!=','<','<=','>','>=']
values=[float('nan'),-float('inf'),-1.,-0.,0.,1.,float('inf')]
for typ in ['f32','f64']:
    src.append(f'fn test_{typ}() {{ var raw: {typ}[>..] = [0.0, -1.0, 1.0]; let z = raw[0];')
    src.append(f'var xs: {typ}[>..] = [z/z, raw[1]/z, raw[1], -z, z, raw[2], raw[2]/z];')
    src.append('for a in xs { for b in xs { for flag in [false, true] {')
    for op in ops:
        c=f'(a {op} b)'
        src.append(f'print({c}, " ", !{c}, " ", {c} && flag, " ", {c} || flag, " ", !({c} && flag), " ", !({c} || flag), " ", if {c} && flag {{1}} else {{0}}, " ", if !{c} || flag {{1}} else {{0}});')
    src.append('} } } }')
    for a in values:
        for b in values:
            for flag in [False,True]:
                for op in ops:
                    c=eval('a '+op+' b')
                    row=[c,not c,c and flag,c or flag,not(c and flag),not(c or flag),int(c and flag),int(not c or flag)]
                    expected.append(' '.join(str(v).lower() for v in row))
src.append('fn main() { test_f32(); test_f64(); }')
p=out/'float_conditions.goose';p.write_text('\n'.join(src)+'\n')
expected='\n'.join(expected)+'\n';(out/'float_conditions.expected').write_text(expected)
def run(cmd,name):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
 (out/(name+'.json')).write_text(json.dumps(dict(command=list(map(str,cmd)),exit=r.returncode,stdout=r.stdout,stderr=r.stderr),indent=2))
 if r.returncode: print(name,'ERROR',r.returncode,r.stderr[:1000]);return None
 return r.stdout
for opt in ['-O0','-O2']:
 actual=run([exe,opt,'--stdlib',root/'stdlib',p],'float-jit'+opt)
 print('JIT',opt,'PASS' if actual==expected else 'FAIL',len((actual or '').splitlines()),'rows')
 if actual is not None and actual != expected:
  for i,(a,b) in enumerate(zip(actual.splitlines(),expected.splitlines()),1):
   if a!=b: print('first mismatch',i,repr(a),repr(b));break
 c=out/'float_conditions.c'; binary=out/'float_conditions'
 if run([exe,opt,'--stdlib',root/'stdlib','--standalone','-o',c,p],'float-emit'+opt) is not None:
  if run(['cc','-O2',c,'-lm','-ldl','-o',binary],'float-cc'+opt) is not None:
   actual=run([binary],'float-native'+opt)
   print('native',opt,'PASS' if actual==expected else 'FAIL')
