#include <stdint.h>
uint64_t invoke_page(uint64_t handle) { return ((uint64_t (*)(void))(uintptr_t)handle)(); }
