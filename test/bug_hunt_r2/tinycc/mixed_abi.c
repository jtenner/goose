#include <stdint.h>

#pragma pack(push, 1)
typedef struct { int64_t x; double y; } Mixed;
#pragma pack(pop)

int32_t scalar_i(int64_t x) { return x == 42; }
int32_t scalar_f(double x) { return x == 3.5; }
int32_t mixed_in(Mixed m, double tail) {
    return m.x == 42 && m.y == 3.5 && tail == 7.25;
}
Mixed mixed_out(void) { Mixed m = {42, 3.5}; return m; }
