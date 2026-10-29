"""Deterministic compiler and JIT inputs. No timings are taken here."""
from pathlib import Path


def r5(root, n=320):
    cells = []
    for name, decl, typ, initial, expression, result in [
        ('scalar', '', 'i64', '1', 'x + 1', 'v == EXPECTED1'),
        ('integers', 'struct S { x: i64, y: i64 }', 'S', 'S { 1, 2 }', 'S { x.x + 1, x.y + 2 }', 'v.x == EXPECTED1 && v.y == EXPECTED2'),
        ('floats', 'struct S { x: f64, y: f64 }', 'S', 'S { 1.0, 2.0 }', 'S { x.x + 1.0, x.y + 2.0 }', 'v.x == EXPECTED1 && v.y == EXPECTED2'),
        ('nested', 'struct I { x: i64, y: i64 }\nstruct S { inner: I }', 'S', 'S { I { 1, 2 } }', 'S { I { x.inner.x + 1, x.inner.y + 2 } }', 'v.inner.x == EXPECTED1 && v.inner.y == EXPECTED2'),
        ('array', 'struct S { items: i64[2] }', 'S', 'S { [1, 2] }', 'S { [x.items[0] + 1, x.items[1] + 2] }', 'v.items[0] == EXPECTED1 && v.items[1] == EXPECTED2'),
    ]:
        text = decl + '\n'
        text += '\n'.join(f'fn step_{i}(x: {typ}) -> {typ} {{ return {expression}; }}' for i in range(n))
        text += f'\nfn main() {{ var v: {typ} = {initial}; for i in 0..65536 {{\n'
        text += '\n'.join(f'v = step_{i}(v);' for i in range(n))
        answer = result.replace('EXPECTED1', str(1+n*65536)).replace('EXPECTED2', str(2+n*131072))
        text += '\n} print(' + answer + '); }\n'
        path = root / (name + '.goose')
        path.write_text(text)
        cells.append({'name': name, 'source': str(path), 'flags': ['-O0', '--jit'], 'expected_stdout': 'true\n', 'primary': True})
    return cells

from future_workloads import r9, r11, r12, r7, r6, r3, r4, r1, r2, r10, r8
