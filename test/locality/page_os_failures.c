#include <assert.h>
#include <errno.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

static unsigned live_mappings;
static int fail_calloc_after, fail_protect, fail_discard, fail_release, fail_map;

static void *test_calloc(size_t count, size_t width) {
    if (fail_calloc_after && !--fail_calloc_after) return NULL;
    return calloc(count, width);
}
static void *test_mmap(void *p, size_t size, int prot, int flags, int fd, off_t offset) {
    if (fail_map) { fail_map = 0; errno = ENOMEM; return MAP_FAILED; }
    void *mapped = mmap(p, size, prot, flags, fd, offset);
    if (mapped != MAP_FAILED) live_mappings++;
    return mapped;
}
static int test_munmap(void *p, size_t size) {
    if (fail_release) { fail_release = 0; errno = EINVAL; return -1; }
    int result = munmap(p, size);
    if (!result) live_mappings--;
    return result;
}
static int test_mprotect(void *p, size_t size, int perm) {
    if (fail_protect && !--fail_protect) {
        assert(size >= (size_t)sysconf(_SC_PAGESIZE));
        assert(!mprotect(p, (size_t)sysconf(_SC_PAGESIZE), perm));
        errno = ENOMEM;
        return -1;
    }
    return mprotect(p, size, perm);
}
static int test_madvise(void *p, size_t size, int advice) {
    if (fail_discard) { fail_discard = 0; errno = EINVAL; return -1; }
    return madvise(p, size, advice);
}

#define GS_NEED_THREADS 1
#define mmap test_mmap
#define munmap test_munmap
#define mprotect test_mprotect
#define madvise test_madvise
#define calloc test_calloc
#include "../../src/runtime/runtime.h"
#include "../../src/runtime/runtime_impl.h"
#include "../../src/runtime/runtime_threads.h"

static int permissions_at(uint64_t address) {
    FILE *maps = fopen("/proc/self/maps", "r");
    assert(maps);
    unsigned long long first, last;
    char line[512], mode[5];
    int permissions = -1;
    while (fgets(line, sizeof(line), maps)) {
        if (sscanf(line, "%llx-%llx %4s", &first, &last, mode) == 3 && first <= address && address < last) {
            permissions = (mode[0] == 'r') | ((mode[1] == 'w') << 1) | ((mode[2] == 'x') << 2);
            break;
        }
    }
    fclose(maps);
    return permissions;
}

int main(void) {
    uint8_t ok;
    uint64_t page = gs_native_page_size();
    fail_calloc_after = 1;
    assert(!gs_page_allocate(2, 0, &ok).generation && !ok && !live_mappings);
    fail_calloc_after = 2;
    assert(!gs_page_allocate(2, 0, &ok).generation && !ok && !live_mappings);
    fail_map = 1;
    assert(!gs_page_allocate(2, 0, &ok).generation && !ok && !live_mappings);

    gs_shared_cap owner = gs_page_allocate(2, 0, &ok);
    assert(ok && live_mappings == 1);
    uint64_t base = gs_unsafe_page_address(owner, 0, "test", 0);
    assert(permissions_at(base) == 0 && permissions_at(base + page) == 0);
    fail_protect = 1;
    assert(!gs_page_change(owner, 0, 2, GS_PAGE_COMMIT, GS_PAGE_WRITE));
    assert(!gs_page_borrow(owner, 0, 1, 1, GS_PAGE_WRITE, &ok).generation && !ok);
    assert(!gs_page_change(owner, 0, 1, GS_PAGE_COMMIT, GS_PAGE_WRITE));
    assert(gs_page_change(owner, 0, 2, GS_PAGE_DECOMMIT, 0));
    assert(gs_page_change(owner, 0, 2, GS_PAGE_COMMIT, GS_PAGE_WRITE));
    assert(permissions_at(base) == 3 && permissions_at(base + page) == 3);
    fail_protect = 1;
    assert(!gs_page_change(owner, 0, 2, GS_PAGE_PUBLISH, 0));
    assert(!gs_page_borrow(owner, 0, 1, 1, GS_PAGE_EXEC, &ok).generation && !ok);
    assert(gs_page_change(owner, 0, 2, GS_PAGE_DECOMMIT, 0));
    assert(gs_page_change(owner, 1, 1, GS_PAGE_COMMIT, GS_PAGE_WRITE));
    assert(gs_page_change(owner, 1, 1, GS_PAGE_PUBLISH, 0));
    assert(permissions_at(base) == 0 && permissions_at(base + page) == 5);
    fail_discard = 1;
    assert(!gs_page_change(owner, 1, 1, GS_PAGE_DECOMMIT, 0));
    assert(!gs_page_borrow(owner, page, 1, 1, GS_PAGE_READ, &ok).generation && !ok);
    assert(gs_page_change(owner, 1, 1, GS_PAGE_DECOMMIT, 0));
    fail_release = 1;
    assert(!gs_shared_close(owner, "test", 0) && live_mappings == 1);
    assert(gs_shared_size(owner, "test", 0) == 2 * page);
    assert(gs_shared_close(owner, "test", 0) && !live_mappings);

    const gs_locality_range ranges[] = {{0, (uint32_t)page, GS_PAGE_EXEC}};
    gs_locality_image im = {.page_size = page, .mapped_size = page, .ranges = ranges, .range_count = 1};
    // Commit changes this page, then fails. The loader must release the
    // complete original reservation and return no usable image capability.
    fail_protect = 1;
    assert(!gs_locality_load(&im, &ok).generation && !ok && !live_mappings);
    fail_protect = 2;
    assert(!gs_locality_load(&im, &ok).generation && !ok && !live_mappings);
    const gs_locality_relocation invalid[] = {{(uint32_t)page, 0, 0, 0, NULL}};
    im.relocations = invalid;
    im.relocation_count = 1;
    assert(!gs_locality_load(&im, &ok).generation && !ok && !live_mappings);

    const uint64_t supplied = 42;
    const gs_locality_range data_range[] = {{0, (uint32_t)page, GS_PAGE_READ}};
    const gs_locality_relocation absolute[] = {
        {0, 16, 5, 1, NULL},
        {8, 0, 0, 1, &supplied},
    };
    im.ranges = data_range;
    im.relocations = absolute;
    im.relocation_count = 2;
    owner = gs_locality_load(&im, &ok);
    assert(ok);
    base = gs_unsafe_page_address(owner, 0, "test", 0);
    assert(permissions_at(base) == 1);
    assert(!gs_page_change(owner, 0, 1, GS_PAGE_PROTECT, GS_PAGE_WRITE));
    gs_shared_cap read = gs_page_borrow(owner, 0, 2, 8, GS_PAGE_READ, &ok);
    assert(ok);
    int64_t count;
    const uint64_t *pointers = gs_unsafe_page_slice(read, 8, 0, &count, "test", 0);
    assert(count == 2 && pointers[0] == base + 21 && pointers[1] == (uintptr_t)&supplied);
    gs_shared_release(read, "test", 0);
    assert(gs_shared_close(owner, "test", 0) && !live_mappings);
    return 0;
}
