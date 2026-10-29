"""R2 compiler-path workload definitions, independent of the active R5 run."""

def cell(root, name, text, flags=None, expected='', primary=True):
    p = root / (name + '.goose')
    p.write_text(text)
    return {'name': name, 'source': str(p), 'flags': flags or ['--check'], 'expected_stdout': expected, 'primary': primary}


def functions(root, name, n, body, decl='', params='flag: bool', args='true', primary=True):
    text = decl + '\n'
    text += '\n'.join(f'fn work_{i}({params}) {{ {body(i)} }}' for i in range(n))
    text += '\nfn main() {\n' + '\n'.join(f'work_{i}({args});' for i in range(n)) + '\n}\n'
    return cell(root, name, text, primary=primary)


def control(root, n):
    return functions(root, 'compiler_control', n, lambda i: 'var x: i64 = 1;\n' + '\n'.join(f'x = x + {j};' for j in range(64)) + 'print(x);', primary=False)


def r11(root, n=320):
    decl = '\n'.join(f'enum E_{i} {{ A {{ x: i64 }}, B }}\ntype Plain_{i} = E_{i};\ntype Frozen_{i} = const E_{i};' for i in range(n))
    out = []
    for name, typ in [('plain_alias', 'Plain'), ('const_alias', 'Frozen')]:
        out.append(functions(root, name, n, lambda i, typ=typ: f'var e: {typ}_{i}.. = E_{i}.A {{ x: 3 }}; match e {{ A &a => {{ print(a.x); }}, B => {{}} }}', decl))
    generic = decl + '\n' + '\n'.join(f'fn read_{i}<T>() {{ var e: T.. = E_{i}.A {{ x: 3 }}; match e {{ A &a => {{ print(a.x); }}, B => {{}} }} }}' for i in range(n))
    generic += '\nfn main() {\n' + '\n'.join(f'read_{i}<const E_{i}>(); read_{i}<E_{i}>();' for i in range(n)) + '\n}\n'
    out.append(cell(root, 'generic_const_plain', generic))
    explicit = decl + '\n' + '\n'.join(f'fn read_{i}<T>() {{ var e: const T.. = E_{i}.A {{ x: 3 }}; match e {{ A &a => {{ print(a.x); }}, B => {{}} }} }}' for i in range(n))
    explicit += '\nfn main() {\n' + '\n'.join(f'read_{i}<E_{i}>(); read_{i}<const E_{i}>();' for i in range(n)) + '\n}\n'
    out.append(cell(root, 'explicit_const_generic', explicit))
    return out + [control(root,n)]


def r12(root, n=320):
    out=[]
    for name, length, reverse in [('short_forward',2,False),('long_forward',32,False),('long_reverse',32,True)]:
        declarations=[]
        for i in range(n):
            declarations.append(f'struct Item_{i} {{ x: i64 }}')
            chain=[f'type Alias_{i}_{j} = ' + ('const ' if j==length//2 else '') + (f'Alias_{i}_{j+1};' if j+1<length else f'Item_{i};') for j in range(length)]
            declarations.extend(reversed(chain) if reverse else chain)
        out.append(functions(root,name,n,lambda i:'\n'.join(f'var value_{j}: Alias_{i}_0 = Item_{i} {{ x: 1 }}; print(value_{j}.x); value_{j} = Item_{i} {{ x: 2 }}; print(value_{j}.x);' for j in range(8)),'\n'.join(declarations)))
    declarations=[]
    for i in range(n):
        declarations.append(f'struct ActiveItem_{i} {{ x: i64 }}')
        chain=[f'type Active_{i}_{j} = ' + ('const ' if j==8 else '') + (f'Active_{i}_{j+1};' if j<15 else f'ActiveItem_{i};') for j in range(16)]
        declarations.extend(chain)
    out.append(functions(root,'conditional_activation',n,lambda i:'const if true {\n'+'\n'.join(f'var value_{j}: Active_{i}_0 = ActiveItem_{i} {{ x: 1 }}; print(value_{j}.x);' for j in range(8))+'\n}','\n'.join(declarations)))
    return out+[control(root,n)]


def r7(root,n=320):
    n *= 8
    text='\n'.join(f'fn fallback_{i}(flag: bool) -> i64 {{ loop {{ break {{ return 7; 3 }}; }}; return 9; }}' for i in range(n))
    text+='\nfn main() {\n'+'\n'.join(f'print(fallback_{i}(true));' for i in range(n))+'\n}\n'
    import shutil
    from build_pair import SCRATCH
    corpus=root/'goose_in_goose'
    shutil.copytree(SCRATCH/'R7'/'A'/'test'/'goose_in_goose',corpus,dirs_exist_ok=True)
    large={'name':'goose_in_goose','source':str(corpus/'main.goose'),'flags':['--check'],'expected_stdout':'','primary':True}
    return [cell(root,'return_break_fallback',text),large,
        functions(root,'valued_breaks',n,lambda i:'let x = block { if flag { break 1; } break 2; }; print(x);'),
        functions(root,'bare_breaks',n,lambda i:'block { if flag { break; } print(1); };'),
        functions(root,'resizable_joins',n,lambda i:'var x: i64[>..] = block { if flag { break [1, 2]; } break [3]; }; print(x.len);'),
        functions(root,'nested_breaks',n,lambda i:'let x = block { if flag { break (block { if flag { break 1; } 2 }); } 3 }; print(x);'),
        control(root,n)]


def r6(root,n=320):
    n *= 8
    bodies={
        'scalar_loops':'var x: i64 = 0; while x < 3 { x++; } print(x);',
        'optional_loops':'var value: i64 = 7; var x: i64? = null; while !x { x .= value; } print(x == null);',
        'compound_optional':'var value: i64 = 7; var x: i64? = null; var y: i64? = null; while !x || y == null { x .= value; y .= value; if flag { break; } } print(x == null, y == null);',
        'break_continue':'var value: i64 = 7; var x: i64? = null; while x == null { x .= value; if flag { break; } continue; } print(x == null);',
    }
    globals_decl='\n'.join(f'var global_{i}: i64? = null;' for i in range(n))
    global_cell=functions(root,'global_optional_loops',n,lambda i:f'while !global_{i} {{ return; }} print(global_{i} == null);',globals_decl)
    return [global_cell]+[functions(root,k,n,lambda i,b=b:b) for k,b in bodies.items()]+[control(root,n)]


def r3(root,n=320):
    n *= 8
    out=[]
    for name, data, body in [('scalar','var value = 4;','print(x);'),('fixed_array','var value: i64[2] = [1, 2];','print(x.len, x[0]);'),('resizable_array','var value: i64[>..] = [1, 2];','print(x.len, x[0]);')]:
        text='\n'.join(f'fn invoke_{i}<F>() {{ {data} F(value); }}' for i in range(n))
        annotation=': i64[>..]&' if name=='resizable_array' else ''
        text+='\nfn main() {\n'+'\n'.join(f'invoke_{i}() {{ x{annotation} => {body} }};' for i in range(n))+'\n}\n'
        out.append(cell(root,('typed_resizable_control' if name=='resizable_array' else name),text,primary=name!='resizable_array'))
    return out+[control(root,n)]


def r4(root,n=320):
    n *= 8
    out=[]
    for name, a, b, param, body in [('scalar','11','22','i64','print(x);'),('fixed','[1, 2]','[3, 4]','i64[2]','print(x.len);'),('slice','aa[..]','bb[..]','i64[:]','print(x.len);'),('untyped','11','22','','print(x);')]:
        text='\n'.join(f'fn values_{i}<F>(c: bool) {{ var aa = [1, 2]; var bb = [3, 4]; F(if c {{ {a} }} else {{ {b} }}); }}' for i in range(n))
        annotation=(': '+param) if param else ''
        text+='\nfn main() {\n'+'\n'.join(f'values_{i}(true) {{ x{annotation} => {body} }}; values_{i}(false) {{ x{annotation} => {body} }};' for i in range(n))+'\n}\n'
        out.append(cell(root,name,text))
    text='\n'.join(f'fn arrays_{i}<F>(c: bool) {{ var a = [1, 2]; var b = [3, 4, 5]; F(if c {{ a[..] }} else {{ b[..] }}); }}\nfn generic_{i}<T>(sample: T, c: bool) {{ arrays_{i}(c) {{ x: T => print(x.len); }}; }}' for i in range(n))
    text+='\nfn main() { var data = [7]; let sample: i64[:] = data;\n'+'\n'.join(f'generic_{i}(sample,true); generic_{i}(sample,false);' for i in range(n))+'\n}\n'
    out.append(cell(root,'generic_explicit_slice',text))
    return out+[control(root,n)]


def r1(root,n=320):
    out=[]
    for locals_ in [1,16,64,256]:
        def body(i,locals_=locals_):
            text='\n'.join(f'var local_{j}: i64 = {j};' for j in range(locals_))+'\nvar hits: i64 = 0;\n'
            text+='\n'.join(f'if local_{j%locals_} == {j%locals_} {{ hits++; }} if local_{j%locals_} != {j+1} {{ hits++; }}' for j in range(32))
            return text+'\nprint(hits);'
        out.append(functions(root,f'equality_locals_{locals_}',max(1,n//4),body))
    return out+[control(root,n)]


def r2(root,n=320):
    out=[]
    declarations='struct Box<T> { value: T }\nstruct WithDefault<T> { value: T, extra: i64 = 7 }\n'
    for name, literal in [('named','Box { value: local_0 }'),('positional','Box { local_0 }'),('nested','Box { value: Box { value: local_0 } }'),('defaults','WithDefault { value: local_0 }'),('explicit','Box<i64> { value: local_0 }')]:
        for locals_ in ([1,64] if name!='explicit' else [64]):
            def body(i,locals_=locals_,literal=literal):
                text='\n'.join(f'var local_{j}: i64 = {j};' for j in range(locals_))
                text+='\n'+'\n'.join(f'let value_{j} = {literal};' for j in range(16))+'\nprint(local_0);'
                return text
            out.append(functions(root,f'{name}_locals_{locals_}',max(1,n//4),body,declarations,primary=name!='explicit'))
    text='\n'.join(f'fn arrays_{i}<F>(c: bool) {{ var a = [1, 2]; var b = [3, 4, 5]; F(if c {{ a[..] }} else {{ b[..] }}); }}\nfn generic_{i}<T>(sample: T, c: bool) {{ arrays_{i}(c) {{ x: T => print(x.len); }}; }}' for i in range(n))
    text+='\nfn main() { var data = [7]; let sample: i64[:] = data;\n'+'\n'.join(f'generic_{i}(sample,true); generic_{i}(sample,false);' for i in range(n))+'\n}\n'
    out.append(cell(root,'generic_explicit_slice',text))
    return out+[control(root,n)]


def r10(root,n=320):
    out=[]
    for operation in ['push','append','alloc_index','alloc_ref']:
        for locals_ in [1,16,64]:
            def body(i,operation=operation,locals_=locals_):
                text='\n'.join(f'var local_{j}: i64 = {j};' for j in range(locals_))+'\n'
                for j in range(8):
                    prefix='reusable ' if operation.startswith('alloc_') else ''
                    arg='[local_0]' if operation=='append' else 'local_0'
                    text+=f'{prefix}var out_{j} = []; out_{j}.{operation}({arg}); print(out_{j}.len);\n'
                return text
            out.append(functions(root,f'{operation}_locals_{locals_}',max(1,n//4),body))
    out.append(functions(root,'typed_push_control',max(1,n//4),lambda i:'var out: i64[>..] = []; out.push(1); out.push(2); print(out.len);',primary=False))
    out.append(functions(root,'typed_append_control',max(1,n//4),lambda i:'var out: i64[>..] = []; out.append([1, 2]); out.append([3]); print(out.len);',primary=False))
    return out+[control(root,n)]


def r8(root,n=320):
    bodies={
        'signed_joins':'\n'.join(f'let value_{j}: i64 = if flag {{ {j} }} else {{ {j+1} }}; print(value_{j});' for j in range(32)),
        'u64_joins':'\n'.join(f'let value_{j}: u64 = if flag {{ 9223372036854775808 }} else {{ 18446744073709551615 }}; print(value_{j});' for j in range(32)),
        'nested_match_break':'\n'.join(f'let value_{j}: i64 = block {{ if flag {{ break (if flag {{ 1 }} else {{ 2 }}); }} match {j} {{ 0 => 3, _ => 4 }} }}; print(value_{j});' for j in range(16)),
    }
    return [functions(root,k,max(1,n//4),lambda i,b=b:b) for k,b in bodies.items()]+[control(root,n)]


def r9(root,n=320):
    out=[]
    decl='''var pool: i64[>..] = [7, 7];
struct Links { a: i64&<u32 in pool>?, b: i64&<u32 in pool>?, c: i64&<u32 in pool>?, d: i64&<u32 in pool>? }
struct Node { value: i64, next: Node&<u32>? }
fn eq_links(a: Links&, b: Links&) -> bool { a == b }
fn eq_node(a: Node&, b: Node&) -> bool { a == b }
'''
    for name, setup, compare in [
        ('pool_equal','let a = Links { pool[0], pool[0], pool[0], pool[0] }; let b = Links { pool[0], pool[0], pool[0], pool[0] };','eq_links(a,b)'),
        ('pool_last_mismatch','let a = Links { pool[0], pool[0], pool[0], pool[0] }; let b = Links { pool[0], pool[0], pool[0], pool[1] };','!eq_links(a,b)'),
        ('pool_null','let a = Links { null, null, null, null }; let b = Links { null, null, null, null };','eq_links(a,b)'),
        ('self_null','var a = Node { 7, null }; var b = Node { 7, null };','eq_node(a,b)'),
    ]:
        loops=n*32768
        text=decl+f'\nfn main() {{ {setup} var hits: i64 = 0; for i in 0..{loops} {{ if {compare} {{ hits++; }} }} print(hits == {loops}); }}\n'
        out.append(cell(root,name,text,['-O0','--jit'],'true\n'))
    # No references: an ordinary code-generation and execution control.
    text=f'fn main() {{ var sum: i64 = 0; for i in 0..{n*131072} {{ sum++; }} print(sum == {n*131072}); }}\n'
    out.append(cell(root,'scalar_control',text,['-O0','--jit'],'true\n',False))
    return out
