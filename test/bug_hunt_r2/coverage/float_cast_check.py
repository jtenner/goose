from pathlib import Path
import subprocess,json,struct,math
root=Path.cwd(); out=Path('/tmp/goose-r2-tinycc'); exe=root/'build-hunt-r2/goose'
types=[f'{s}{w}' for s in ('i','u') for w in (8,16,32,64)]
vals=[0.,-0.,0.5,-0.5,1.5,-1.5,127.5,-128.5,255.5,256.5,32767.5,-32768.5,65535.5,2**31-0.5,-2**31-0.5,2**32-0.5,2.**53-1,2.**53,2.**63-1024,-2.**63,2.**63,2.**63+2048,2.**64-2048,2.**64,2.**64+4096,-2.**64-4096,1e20,-1e20]
src=[];expected=[]
for typ in ('f32','f64'):
    sourcevals=[struct.unpack('f',struct.pack('f',v))[0] if typ=='f32' else v for v in vals]
    src.append(f'fn test_{typ}() {{ var vals: {typ}[>..] = ['+', '.join(repr(v) for v in sourcevals)+'];')
    src.append('for n in vals { print('+', " ", '.join('n as! '+t for t in types)+'); } }')
    for n in sourcevals:
        row=[]
        for t in types:
            b=int(t[1:]); v=math.trunc(n)%(1<<b)
            if t[0]=='i' and v>=1<<(b-1): v-=1<<b
            row.append(str(v))
        expected.append(' '.join(row))
src.append('fn main() { test_f32(); test_f64(); }')
p=out/'float_casts.goose';p.write_text('\n'.join(src)+'\n');expected='\n'.join(expected)+'\n'
(out/'float_casts.expected').write_text(expected)
def run(cmd,name):
 r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
 (out/(name+'.json')).write_text(json.dumps(dict(command=list(map(str,cmd)),exit=r.returncode,stdout=r.stdout,stderr=r.stderr),indent=2))
 if r.returncode: print(name,'ERROR',r.returncode,r.stderr[:1000]);return None
 return r.stdout
for opt in ('-O0','-O2'):
 actual=run([exe,opt,'--stdlib',root/'stdlib',p],'casts-jit'+opt)
 print('JIT',opt,'PASS' if actual==expected else 'FAIL',len((actual or '').splitlines()),'rows')
 if actual is not None and actual != expected:
  for i,(a,b) in enumerate(zip(actual.splitlines(),expected.splitlines()),1):
   if a!=b: print('first mismatch',i,repr(a),repr(b));break
 c=out/'float_casts.c'; binary=out/'float_casts'
 if run([exe,opt,'--stdlib',root/'stdlib','--standalone','-o',c,p],'casts-emit'+opt) is not None:
  if run(['cc','-O2',c,'-lm','-ldl','-o',binary],'casts-cc'+opt) is not None:
   actual=run([binary],'casts-native'+opt)
   print('native',opt,'PASS' if actual==expected else 'FAIL')
