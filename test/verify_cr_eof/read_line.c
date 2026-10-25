/* Focused runtime test. Build with the selected commit's real headers. */
#define GS_RUNTIME_OBJECT 1
#include "runtime.h"
#include "runtime_impl.h"
#include "runtime_threads.h"
#include "runtime_ext.h"
#include "runtime_os.h"
#include <assert.h>

int main(int argc, char **argv) {
    uint8_t bytes[4096];
    gs_stack stack = {bytes};
    gs_rhdr header = {bytes, 0};
    gs_rref out = {&header, &stack};
    if (argc == 2) gs_bld_append(out, argv[1], (int64_t)strlen(argv[1]));
    puts(gs_os_read_line(out) ? "true" : "false");
    assert(stack.top == header.base + header.len);
    for (int64_t i = 0; i < header.len; ++i) printf("%u\n", (unsigned)bytes[i]);
    puts(gs_os_read_line(out) ? "true" : "false");
    assert(stack.top == header.base + header.len);
    return 0;
}
