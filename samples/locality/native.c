#include <stdint.h>

uint64_t native_bias(uint64_t value) { return value + 3; }

uint64_t invoke_lane(uint64_t address, uint64_t value) {
    return ((uint64_t (*)(uint64_t))(uintptr_t)address)(value);
}
