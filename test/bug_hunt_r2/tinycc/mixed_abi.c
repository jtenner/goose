#include <stdint.h>

#pragma pack(push, 1)
typedef struct { int64_t x; double y; } Mixed;
typedef struct { double x; int64_t y; } Reverse;
#pragma pack(pop)

int32_t scalar_i(int64_t x) { return x == 42; }
int32_t scalar_f(double x) { return x == 3.5; }
int32_t mixed_in(Mixed m, double tail) {
    return m.x == 42 && m.y == 3.5 && tail == 7.25;
}
Mixed mixed_out(void) { Mixed m = {42, 3.5}; return m; }
int32_t reverse_in(Reverse m) { return m.x == 3.5 && m.y == 42; }
Reverse reverse_out(void) { Reverse m = {3.5, 42}; return m; }
int32_t mixed_after_5(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e,
                      Mixed m, double tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 &&
           m.x == 42 && m.y == 3.5 && tail == 7.25;
}
int32_t mixed_after_6(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e,
                      int64_t f, Mixed m, double tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 &&
           m.x == 42 && m.y == 3.5 && tail == 7.25;
}
int32_t mixed_after_8f(double a, double b, double c, double d, double e,
                       double f, double g, double h, Mixed m, int64_t tail) {
    return a == 1 && b == 2 && c == 3 && d == 4 && e == 5 && f == 6 &&
           g == 7 && h == 8 && m.x == 42 && m.y == 3.5 && tail == 9;
}
