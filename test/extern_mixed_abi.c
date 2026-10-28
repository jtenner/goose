#include <stdint.h>
#include <stdarg.h>

/* Goose's records are packed. These fields still have natural offsets. */
#pragma pack(push, 1)
typedef struct { int64_t x; double y; } Mixed;
typedef struct { double y; int64_t x; } Reverse;
typedef struct { int64_t x; float y[2]; } Array;
typedef struct { Mixed value; } Nested;
typedef struct { int32_t x; float y; } One;
typedef struct { int64_t x, y; } Ints;
typedef struct { double x, y; } Floats;
typedef struct { uint8_t x; double y; } Unaligned;
#pragma pack(pop)

int32_t scalar_i(int64_t x) { return x == 42; }
int32_t scalar_f(double x) { return x == 3.5; }
int32_t mixed(Mixed m, double tail) { return m.x == 42 && m.y == 3.5 && tail == 7.25; }
int32_t reverse(Reverse m, int64_t tail) { return m.x == 42 && m.y == 3.5 && tail == 73; }
int32_t array(Array m) { return m.x == 42 && m.y[0] == 3.5f && m.y[1] == 7.25f; }
int32_t nested(Nested m, double tail) { return mixed(m.value, tail); }
int32_t one(One m) { return m.x == 42 && m.y == 3.5f; }
int32_t ints(Ints m) { return m.x == 42 && m.y == 73; }
int32_t floats(Floats m) { return m.x == 3.5 && m.y == 7.25; }
int32_t unaligned(Unaligned m) { return m.x == 42 && m.y == 3.5; }
Mixed mixed_out(void) { Mixed m = {42, 3.5}; return m; }
Reverse reverse_out(void) { Reverse m = {3.5, 42}; return m; }
Array array_out(void) { Array m = {42, {3.5f, 7.25f}}; return m; }
/* Exhaust either bank: the whole mixed record must go to the stack.
   The final scalar checks that failed allocation did not consume a register. */
int32_t gp_full(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e, int64_t f,
                Mixed m, double tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 && mixed(m, tail);
}
int32_t sse_full(double a, double b, double c, double d, double e, double f,
                 double g, double h, Mixed m, int64_t tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 && g == 7 && h == 8
        && mixed(m, 7.25) && tail == 73;
}
int32_t gp_edge(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e,
                Mixed m, double tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && mixed(m, tail);
}
int32_t sse_edge(double a, double b, double c, double d, double e, double f,
                 double g, Mixed m, int64_t tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 && g == 7
        && mixed(m, 7.25) && tail == 73;
}
/* Native C calls the TinyCC callback, so agreement within TinyCC cannot hide
   a matching caller/callee ABI error. */
int32_t callback(uint64_t address) {
    Mixed (*fn)(Mixed) = (Mixed (*)(Mixed))(uintptr_t)address;
    Mixed in = {42, 3.5}, out = fn(in);
    return out.x == 43 && out.y == 7.25;
}
int32_t reverse_callback(uint64_t address) {
    Reverse (*fn)(Reverse) = (Reverse (*)(Reverse))(uintptr_t)address;
    Reverse in = {3.5, 42}, out = fn(in);
    return out.x == 43 && out.y == 7.25;
}

int32_t callback_gp_full(uint64_t address) {
    int32_t (*fn)(int64_t, int64_t, int64_t, int64_t, int64_t, int64_t, Mixed, double)
        = (void *)(uintptr_t)address;
    Mixed in = {42, 3.5};
    return fn(1, 2, 3, 4, 5, 6, in, 7.25);
}
int32_t callback_sse_full(uint64_t address) {
    int32_t (*fn)(double, double, double, double, double, double, double, double, Mixed, int64_t)
        = (void *)(uintptr_t)address;
    Mixed in = {42, 3.5};
    return fn(1, 2, 3, 4, 5, 6, 7, 8, in, 73);
}
int32_t callback_variadic(uint64_t address) {
    int32_t (*fn)(Mixed, ...) = (void *)(uintptr_t)address;
    Mixed in = {42, 3.5};
    return fn(in, (int64_t)73, 7.25);
}

#include "extern_mixed_abi_types.h"
int32_t bitfield_callback(uint64_t address) {
    R5Bits (*fn)(R5Bits) = (void *)(uintptr_t)address;
    R5Bits in = {17, UINT64_C(0x12345678912345), 3.5}, out = fn(in);
    return out.x == 18 && out.z == (UINT64_C(0x12345678912345) ^ 1) && out.y == 7.25;
}
int32_t union_callback(uint64_t address) {
    R5Union (*fn)(R5Union) = (void *)(uintptr_t)address;
    R5Union in, out;
    in.mixed.x = INT64_C(0x12345678912345);
    in.mixed.y = 3.5;
    out = fn(in);
    return out.mixed.x == INT64_C(0x12345678912346) && out.mixed.y == 7.25;
}
