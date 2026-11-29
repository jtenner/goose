#include <stdint.h>

int64_t signal_leaf(int64_t n);
int64_t signal_middle(int64_t n);
int64_t signal_test_run(int64_t mode, uint64_t address, int64_t input);

static inline int64_t signal_bridge(int64_t mode, int64_t n) {
    return signal_test_run(mode, (uintptr_t)&signal_middle, n);
}

static inline int64_t signal_nested_bridge(int64_t n) {
    return signal_test_run(0, (uintptr_t)&signal_leaf, n);
}
