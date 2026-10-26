from pathlib import Path
import subprocess,json
root=Path.cwd(); out=Path('/tmp/goose-r2-tinycc')
exe=root/'build-hunt-r2/goose'
types=[f'{s}{w}' for s in ('i','u') for w in (8,16,32,64)]
source=[]; main=[]; expected=[]
for t in types:
    bits=int(t[1:]); signed=t[0]=='i'
    lo=-(1<<(bits-1)) if signed else 0
    hi=(1<<(bits-1))-1 if signed else (1<<bits)-1
    vals=sorted(set([lo,lo+1,0,1,2,hi//2,hi-1,hi]+([-2,-1] if signed else [])))
    source.append(f'fn test_{t}() {{ var xs: {t}[>..] = ['+', '.join(map(str,vals))+'];')
    source.append('for a in xs {')
    source.append('print('+', " ", '.join(f'a as! {d}' for d in types)+');')
    for a in vals:
        row=[]
        for dest in types:
            db=int(dest[1:]); v=a% (1<<db)
            if dest[0]=='i' and v >= (1<<(db-1)): v-=1<<db
            row.append(str(v))
        expected.append(' '.join(row))
    source.append('for b in xs {')
    source.append('print(a == b, " ", a != b, " ", a < b, " ", a <= b, " ", a > b, " ", a >= b);')
    source.append('if b != 0 && !(a == '+str(lo)+' && b == -1) {' if signed else 'if b != 0 {')
    source.append('print(a / b, " ", a % b); }')
    source.append('}')
    source.append('for n in [-1, 0, 1, 7, 8, 15, 16, 31, 32, 63, 64, 65] { print(a << n, " ", a >> n); }')
    source.append('} }')
    main.append(f'test_{t}();')
    # expected generation must match interleaved casts/comparisons/shifts
    castrows=expected[-len(vals):]; del expected[-len(vals):]
    for a,castrow in zip(vals,castrows):
        expected.append(castrow)
        for b in vals:
            expected.append(' '.join(str(x).lower() for x in (a==b,a!=b,a<b,a<=b,a>b,a>=b)))
            if b != 0 and not (signed and a==lo and b==-1):
                div=abs(a)//abs(b)*(1 if (a>=0)==(b>=0) else -1)
                expected.append(f'{div} {a%abs(b)}')
        for n in [-1,0,1,7,8,15,16,31,32,63,64,65]:
            l=(a<<(n&(bits-1)))%(1<<bits)
            if signed and l >= 1<<(bits-1): l-=1<<bits
            expected.append(f'{l} {a>>(n&(bits-1))}')
source.append('fn main() {'+' '.join(main)+'}')
p=out/'scalar_matrix.goose'; p.write_text('\n'.join(source)+'\n')
expected='\n'.join(expected)+'\n'; (out/'scalar_matrix.expected').write_text(expected)
def run(cmd,name):
    r=subprocess.run(list(map(str,cmd)),capture_output=True,text=True)
    (out/f'{name}.json').write_text(json.dumps(dict(command=list(map(str,cmd)),exit=r.returncode,stdout=r.stdout,stderr=r.stderr),indent=2))
    if r.returncode: print(name,'COMMAND FAILED',r.returncode,r.stderr[:1000]); return None
    return r.stdout
for opt in ['-O0','-O2']:
    actual=run([exe,opt,'--stdlib',root/'stdlib',p],f'scalar-jit{opt}')
    if actual is None: continue
    same=actual==expected
    print('JIT',opt,'PASS' if same else 'FAIL',len(actual.splitlines()),'rows')
    if not same:
        for i,(a,b) in enumerate(zip(actual.splitlines(),expected.splitlines()),1):
            if a!=b: print('first mismatch',i,repr(a),repr(b));break
    c=out/'scalar_matrix.c'; binary=out/'scalar_matrix'
    if run([exe,opt,'--stdlib',root/'stdlib','--standalone','-o',c,p],f'scalar-emit{opt}') is not None:
        if run(['cc','-O2',c,'-lm','-ldl','-o',binary],f'scalar-cc{opt}') is not None:
            actual=run([binary],f'scalar-native{opt}')
            print('native',opt,'PASS' if actual==expected else 'FAIL')
