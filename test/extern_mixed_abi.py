"""SysV mixed eightbyte ABI checks against an independently built C library."""
import argparse
import json
import platform
from pathlib import Path
import sys

import toolchain as tc

DECLS = '''
struct Mixed { x: i64, y: f64 }
struct Reverse { y: f64, x: i64 }
struct Array { x: i64, y: f32[2] }
struct Nested { value: Mixed }
struct One { x: i32, y: f32 }
struct Ints { x: i64, y: i64 }
struct Floats { x: f64, y: f64 }
struct Unaligned { x: u8, y: f64 }
extern "LIBRARY" {
    fn scalar_i(x: i64) -> i32;
    fn scalar_f(x: f64) -> i32;
    fn mixed(m: Mixed, tail: f64) -> i32;
    fn reverse(m: Reverse, tail: i64) -> i32;
    fn array(m: Array) -> i32;
    fn nested(m: Nested, tail: f64) -> i32;
    fn one(m: One) -> i32;
    fn ints(m: Ints) -> i32;
    fn floats(m: Floats) -> i32;
    fn unaligned(m: Unaligned) -> i32;
    fn mixed_out() -> Mixed;
    fn reverse_out() -> Reverse;
    fn array_out() -> Array;
    fn gp_full(a: i64, b: i64, c: i64, d: i64, e: i64, f: i64, m: Mixed, tail: f64) -> i32;
    fn sse_full(a: f64, b: f64, c: f64, d: f64, e: f64, f: f64, g: f64, h: f64, m: Mixed, tail: i64) -> i32;
    fn gp_edge(a: i64, b: i64, c: i64, d: i64, e: i64, m: Mixed, tail: f64) -> i32;
    fn sse_edge(a: f64, b: f64, c: f64, d: f64, e: f64, f: f64, g: f64, m: Mixed, tail: i64) -> i32;
    fn callback(address: u64) -> i32;
    fn reverse_callback(address: u64) -> i32;
    fn callback_gp_full(address: u64) -> i32;
    fn callback_sse_full(address: u64) -> i32;
    fn callback_variadic(address: u64) -> i32;
    fn bitfield_callback(address: u64) -> i32;
    fn union_callback(address: u64) -> i32;
}
extern fn mixed_callback_address() -> u64;
extern fn reverse_callback_address() -> u64;
extern fn gp_full_callback_address() -> u64;
extern fn sse_full_callback_address() -> u64;
extern fn variadic_callback_address() -> u64;
extern fn bitfield_callback_address() -> u64;
extern fn union_callback_address() -> u64;
'''
CASES = {
    'scalar': ('print(scalar_i(42)); print(scalar_f(3.5));', '1\n1\n'),
    'argument': ('print(mixed(Mixed {42, 3.5}, 7.25));', '1\n'),
    'reverse': ('print(reverse(Reverse {3.5, 42}, 73));', '1\n'),
    'array': ('print(array(Array {42, [3.5, 7.25]}));', '1\n'),
    'nested': ('print(nested(Nested {Mixed {42, 3.5}}, 7.25));', '1\n'),
    'one': ('print(one(One {42, 3.5}));', '1\n'),
    'ints': ('print(ints(Ints {42, 73}));', '1\n'),
    'floats': ('print(floats(Floats {3.5, 7.25}));', '1\n'),
    'unaligned': ('print(unaligned(Unaligned {42, 3.5}));', '1\n'),
    'return': ('let m = mixed_out(); print(m.x == 42); print(m.y == 3.5);', 'true\ntrue\n'),
    'reverse_return': ('let m = reverse_out(); print(m.x == 42); print(m.y == 3.5);', 'true\ntrue\n'),
    'array_return': ('let m = array_out(); print(m.x == 42); print(m.y[0] == 3.5); print(m.y[1] == 7.25);', 'true\ntrue\ntrue\n'),
    'gp_full': ('print(gp_full(1, 2, 3, 4, 5, 6, Mixed {42, 3.5}, 7.25));', '1\n'),
    'sse_full': ('print(sse_full(1, 2, 3, 4, 5, 6, 7, 8, Mixed {42, 3.5}, 73));', '1\n'),
    'gp_edge': ('print(gp_edge(1, 2, 3, 4, 5, Mixed {42, 3.5}, 7.25));', '1\n'),
    'sse_edge': ('print(sse_edge(1, 2, 3, 4, 5, 6, 7, Mixed {42, 3.5}, 73));', '1\n'),
    'callback': ('print(callback(mixed_callback_address()));', '1\n'),
    'reverse_callback': ('print(reverse_callback(reverse_callback_address()));', '1\n'),
    'callback_gp_full': ('print(callback_gp_full(gp_full_callback_address()));', '1\n'),
    'callback_sse_full': ('print(callback_sse_full(sse_full_callback_address()));', '1\n'),
    'callback_variadic': ('print(callback_variadic(variadic_callback_address()));', '1\n'),
    'callback_bitfield': ('print(bitfield_callback(bitfield_callback_address()));', '1\n'),
    'callback_union': ('print(union_callback(union_callback_address()));', '1\n'),
    'negative': ('print(mixed(Mixed {41, 3.5}, 7.25)); print(mixed(Mixed {42, 4.5}, 7.25)); print(mixed(Mixed {42, 3.5}, 8.25));', '0\n0\n0\n'),
}
HEADER = '''
#include <stdarg.h>
#include "R5_RAW_TYPES"
static R5Bits bitfield_callback_impl(R5Bits m) { m.x += 1; m.z ^= 1; m.y += 3.75; return m; }
static R5Union union_callback_impl(R5Union m) { m.mixed.x += 1; m.mixed.y += 3.75; return m; }
static uint64_t bitfield_callback_address(void) { return (uint64_t)(uintptr_t)bitfield_callback_impl; }
static uint64_t union_callback_address(void) { return (uint64_t)(uintptr_t)union_callback_impl; }
static Mixed_g mixed_callback(Mixed_g m) { m.x_g += 1; m.y_g += 3.75; return m; }
static Reverse_g reverse_callback(Reverse_g m) { m.x_g += 1; m.y_g += 3.75; return m; }
static int32_t gp_full_callback(int64_t a, int64_t b, int64_t c, int64_t d,
        int64_t e, int64_t f, Mixed_g m, double tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6
        && m.x_g == 42 && m.y_g == 3.5 && tail == 7.25;
}
static int32_t sse_full_callback(double a, double b, double c, double d,
        double e, double f, double g, double h, Mixed_g m, int64_t tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 && g == 7 && h == 8
        && m.x_g == 42 && m.y_g == 3.5 && tail == 73;
}
static int32_t variadic_callback(Mixed_g m, ...) {
    va_list ap;
    int64_t tail_i;
    double tail_f;
    va_start(ap, m);
    tail_i = va_arg(ap, int64_t);
    tail_f = va_arg(ap, double);
    va_end(ap);
    return m.x_g == 42 && m.y_g == 3.5 && tail_i == 73 && tail_f == 7.25;
}
static uint64_t gp_full_callback_address(void) { return (uint64_t)(uintptr_t)gp_full_callback; }
static uint64_t sse_full_callback_address(void) { return (uint64_t)(uintptr_t)sse_full_callback; }
static uint64_t variadic_callback_address(void) { return (uint64_t)(uintptr_t)variadic_callback; }
static uint64_t mixed_callback_address(void) { return (uint64_t)(uintptr_t)mixed_callback; }
static uint64_t reverse_callback_address(void) { return (uint64_t)(uintptr_t)reverse_callback; }
'''


def check_mixed_abi(exe, cc, base, *, jit, runtime, extra=(), records=None):
    if platform.machine().lower() not in ('x86_64', 'amd64') or tc.IS_WINDOWS:
        return 0
    base = (Path(base) / 'mixed-abi').resolve()
    base.mkdir(parents=True, exist_ok=True)
    if not cc:
        return 0
    records = records if records is not None else []
    lib = base / ('libmixed.dylib' if tc.IS_MACOS else 'libmixed.so')
    ok, log = cc.compile_shared(Path(__file__).with_suffix('.c'), lib, opt=2, extra=extra)
    records.append(dict(name='library-build', exit_status=0 if ok else 1, stdout=log, stderr=''))
    if not ok:
        raise RuntimeError('mixed ABI library build:\n' + log)
    header = base / 'callbacks.h'
    tc.write_text(header, HEADER.replace('R5_RAW_TYPES', Path(__file__).with_name('extern_mixed_abi_types.h').resolve().as_posix()))
    failures, checks = [], 0

    def run(name, argv, expected=None):
        code, out, err = tc.run_capture(argv)
        records.append(dict(name=name, command=list(map(str, argv)), exit_status=code,
                            stdout=out, stderr=err, expected=expected))
        if code or tc.sanitizer_failure(err) or (expected is not None and out != expected):
            failures.append(f'{name}: exit {code}, expected {expected!r}, got {out!r}\n{err}')
            return False
        return True

    for name, (body, expected) in CASES.items():
        source = base / (name + '.goose')
        tc.write_text(source, DECLS.replace('LIBRARY', str(lib)) + '\nfn main() { ' + body + ' }\n')
        for level in (0, 2):
            label = f'{name}-O{level}'
            flags = [f'-O{level}', '--include', header]
            if jit:
                checks += 1
                run(label + '-jit', [exe, *flags, '--jit', source], expected)
            cfile = base / f'{label}.c'
            if not run(label + '-emit', [exe, *flags, '-o', cfile, source]):
                continue
            binary = cfile.with_suffix(tc.EXE_SUFFIX)
            ok, log = cc.compile(cfile, binary, opt=level if not extra else 1, extra=extra,
                                 strict_decls=True, runtime=runtime)
            records.append(dict(name=label + '-native-build', exit_status=0 if ok else 1,
                                stdout=log, stderr=''))
            if not ok:
                failures.append(label + '-native-build:\n' + log)
                continue
            checks += 1
            run(label + '-native', [binary], expected)
    if failures:
        raise RuntimeError(f'{len(failures)} failures in {checks} execution checks:\n' + '\n'.join(failures))
    return checks


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--exe', required=True)
    ap.add_argument('--base', required=True)
    ap.add_argument('--records', required=True)
    args = ap.parse_args()
    exe = Path(args.exe).resolve()
    cc = next(iter(tc.find_ccs().values()))
    records = []
    try:
        count = check_mixed_abi(exe, cc, args.base, jit=True,
                               runtime=tc.GooseRuntime(exe, Path(args.base) / 'runtime'), records=records)
        print(f'mixed ABI: {count} execution checks passed')
    finally:
        Path(args.records).write_text(json.dumps(records, indent=2) + '\n')
