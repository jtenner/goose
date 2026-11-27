#include <stdint.h>
#include <stdlib.h>

/* Goose u64 maps to uint64_t, which can differ from size_t on 64-bit hosts. */
static inline void *goose_test_malloc(uint64_t bytes) {
    return malloc((size_t)bytes);
}
