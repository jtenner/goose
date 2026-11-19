/* Direct runtime regression: bounded resource use under repeated worker
   creation, including workers nobody joins, concurrent/repeated waits and
   contained workers that abort, whose messages the runtime keeps until a
   wait takes them. Small limits make a region registry that leaks
   entries fail quickly. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <malloc.h>
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#else
#include <sys/mman.h>
#include <unistd.h>
#endif

static volatile long live_allocations, live_regions;

static long counter_add(volatile long *p, long n) {
#ifdef _WIN32
    return InterlockedExchangeAdd(p, n);
#else
    return __sync_fetch_and_add(p, n);
#endif
}

static void check(int ok, const char *what) {
    if (!ok) {
        fprintf(stderr, "runtime lifecycle check failed: %s\n", what);
        exit(2);
    }
}

static void *counted_malloc(size_t size) {
    void *p = malloc(size);
    if (p) counter_add(&live_allocations, 1);
    return p;
}

static void *counted_calloc(size_t n, size_t size) {
    void *p = calloc(n, size);
    if (p) counter_add(&live_allocations, 1);
    return p;
}

static void counted_free(void *p) {
    if (p) counter_add(&live_allocations, -1);
    free(p);
}

/* A block made from nothing is one more; a grown one is the same block. */
static void *counted_realloc(void *p, size_t size) {
    void *q = realloc(p, size);
    if (q && !p) counter_add(&live_allocations, 1);
    return q;
}

/* gs_aligned_calloc hands stack blocks and globals instances out with the
   aligned pair (runtime.h); they go into the same count. */
#ifdef _WIN32
static void *counted_aligned_malloc(size_t size, size_t align) {
    void *p = _aligned_malloc(size, align);
    if (p) counter_add(&live_allocations, 1);
    return p;
}

static void counted_aligned_free(void *p) {
    if (p) counter_add(&live_allocations, -1);
    _aligned_free(p);
}
#else
static void *counted_aligned_alloc(size_t align, size_t size) {
    void *p = aligned_alloc(align, size);
    if (p) counter_add(&live_allocations, 1);
    return p;
}
#endif

#ifdef _WIN32
static void *counted_virtual_alloc(void *base, SIZE_T size, DWORD kind, DWORD prot) {
    void *p = VirtualAlloc(base, size, kind, prot);
    if (p && (kind & MEM_RESERVE)) counter_add(&live_regions, 1);
    return p;
}

static BOOL counted_virtual_free(void *base, SIZE_T size, DWORD kind) {
    BOOL ok = VirtualFree(base, size, kind);
    if (ok && kind == MEM_RELEASE) counter_add(&live_regions, -1);
    return ok;
}
#define VirtualAlloc counted_virtual_alloc
#define VirtualFree counted_virtual_free
#else
static void *counted_mmap(void *base, size_t size, int prot, int flags, int fd, off_t off) {
    void *p = mmap(base, size, prot, flags, fd, off);
    if (p != MAP_FAILED) counter_add(&live_regions, 1);
    return p;
}

static int counted_munmap(void *base, size_t size) {
    int result = munmap(base, size);
    if (!result) counter_add(&live_regions, -1);
    return result;
}
#define mmap counted_mmap
#define munmap counted_munmap
#endif

#define malloc counted_malloc
#define calloc counted_calloc
#define free counted_free
#define realloc counted_realloc
#ifdef _WIN32
#define _aligned_malloc counted_aligned_malloc
#define _aligned_free counted_aligned_free
#else
#define aligned_alloc counted_aligned_alloc
#endif
#define GS_NEED_THREADS 1
#define GS_MAX_STACKS 8
#define GS_STACK_RESERVE (256u << 10)
#define GS_STACK_GAP (64u << 10)
#include "../../src/runtime/runtime.h"
#include "../../src/runtime/runtime_impl.h"
#include "../../src/runtime/runtime_threads.h"

static gs_mutex test_mutex = GS_MUTEX_INIT;
static gs_cond test_cond = GS_COND_INIT;
static int gate_open, waiters_ready;
static int64_t descendant_id;

/* A stack's region: the one its init reserved, whose page-aligned base the
   stack's top starts colored from. */
static gs_region *stack_region(gs_stack *s) {
    for (long i = 0; i < gs_nregions; i++)
        if (gs_regions[i].stack == s) return &gs_regions[i];
    return NULL;
}

static void exercise_stacks(uint8_t *args) {
    int64_t stamp;
    memcpy(&stamp, args, sizeof(stamp));
    check(gs_nregions == 0, "worker starts without old mappings");
    gs_stack_block(GS_MAX_STACKS);
    check(gs_nregions == GS_MAX_STACKS, "worker owns its region registry");
    for (int i = 0; i < GS_MAX_STACKS; ++i) {
        gs_region *r = stack_region(GS(i));
        check(r && GS(i)->top == r->base + ((size_t)(r - gs_regions) % 64) * 64,
              "a stack's top starts at its region's colored offset");
        GS(i)->top[0] = (uint8_t)stamp;
        r->base[r->usable - 1] = (uint8_t)(stamp + i);
    }
    for (int i = 0; i < GS_MAX_STACKS; ++i) {
        gs_region *r = stack_region(GS(i));
        check(GS(i)->top[0] == (uint8_t)stamp, "concurrent mappings are disjoint");
        check(r->base[r->usable - 1] == (uint8_t)(stamp + i),
              "last usable page is accessible");
    }
}

static void gated_worker(uint8_t *args) {
    exercise_stacks(args);
    gs_mutex_lock(&test_mutex);
    while (!gate_open) gs_cond_wait(&test_cond, &test_mutex);
    gs_mutex_unlock(&test_mutex);
    int64_t stamp;
    memcpy(&stamp, args, sizeof(stamp));
    check(GS(0)->top[0] == (uint8_t)stamp, "other workers' exits preserve this storage");
}

static void spawning_worker(uint8_t *args) {
    exercise_stacks(args);
    int64_t child = gs_thread_spawn(gated_worker, args, sizeof(int64_t), 0);
    gs_mutex_lock(&test_mutex);
    descendant_id = child;
    gs_mutex_unlock(&test_mutex);
}

static void waiting_worker(uint8_t *args) {
    int64_t target;
    memcpy(&target, args, sizeof(target));
    gs_mutex_lock(&test_mutex);
    ++waiters_ready;
    gs_cond_broadcast(&test_cond);
    gs_mutex_unlock(&test_mutex);
    gs_thread_wait(target, NULL, NULL, __FILE__, __LINE__);
    gs_thread_wait(target, NULL, NULL, __FILE__, __LINE__);
}

/* As a thunk does, a globals instance, then an abort past it: the contained
   worker's storage is released as on a return. */
static void aborting_worker(uint8_t *args) {
    exercise_stacks(args);
    gs_gl = gs_aligned_calloc(64);
    check(gs_gl != NULL, "allocate a globals instance");
    gs_abort(GS_E_ASSERT, __FILE__, __LINE__);
}

/* An abort raised under the worker registry's lock, which must be free
   again once the worker has ended. */
static void bad_waiting_worker(uint8_t *args) {
    (void)args;
    gs_thread_wait(-1, NULL, NULL, __FILE__, __LINE__);
}

/* Observe exit without calling thread_wait: cleanup must not depend on join. */
static void wait_quiescent(void) {
    gs_mutex_lock(&gs_threads_mutex);
    while (gs_threads) gs_cond_wait(&gs_threads_done, &gs_threads_mutex);
    gs_mutex_unlock(&gs_threads_mutex);
}

static void check_baseline(long allocations, long regions) {
    check(counter_add(&live_allocations, 0) == allocations,
          "all worker records, arguments and stack blocks released");
    check(counter_add(&live_regions, 0) == regions, "all worker reservations released");
    check(gs_nregions == 1 && GS(0)->top[0] == 99, "main storage survives worker exit");
}

/* Ordinary native payload stores are published by runtime completion. Each
   worker owns one slot; main never reads it until wait returns. There are no
   volatile accesses or fixture atomics that could supply a substitute barrier. */
static int64_t completion_payload[8][128];
static void completion_writer(uint8_t *packet) {
    int64_t slot;
    memcpy(&slot, packet, sizeof slot);
    for (int j = 0; j < 128; ++j) completion_payload[slot][j] = slot * 128 + j + 1;
}

static void check_completion_visibility(void) {
    for (int round = 0; round < 64; ++round) {
        int64_t ids[8];
        memset(completion_payload, 0, sizeof completion_payload);
        for (int64_t slot = 0; slot < 8; ++slot)
            ids[slot] = gs_thread_spawn(completion_writer, &slot, sizeof slot, 0);
        for (int slot = 7; slot >= 0; --slot) {
            check(gs_thread_wait(ids[slot], NULL, NULL, __FILE__, __LINE__), "completion returned");
            for (int j = 0; j < 128; ++j)
                check(completion_payload[slot][j] == slot * 128 + j + 1,
                      "join publishes all ordinary native payload writes");
        }
    }
}

static void check_channel_lifecycle(void) {
    uint64_t generation = 0;
    for (int round = 0; round < 256; ++round) {
        gs_handle h = gs_channel_create(1, __FILE__, __LINE__);
        check(h.slot == 0, "closed channel registry slot is reused");
        check(h.generation > generation, "reused channel slot gets a new generation");
        generation = h.generation;
        int64_t value = round;
        check(gs_channel_send(h, &value, sizeof value, 0, __FILE__, __LINE__),
              "channel queues a copied message");
        gs_channel_handoff(h, __FILE__, __LINE__);
        void *child = gs_channel_pending_take();
        gs_channel_lease *main_context = gs_channel_context;
        gs_channel_context = NULL;
        gs_channel_context_begin(child);
        gs_channel_context_cleanup();
        gs_channel_context = main_context;
        check(gs_channels[0] && gs_channels[0]->refs == 1,
              "worker-packet retention releases independently");
        gs_channel_context_cleanup();
        check(gs_nchannels == 0 && gs_channels[0] == NULL,
              "last program-instance release reclaims channel state and messages");
    }
}

int main(void) {
#ifndef _WIN32
    struct sigaction before;
    check(!sigaction(SIGSEGV, NULL, &before), "read the fault handling the runtime will find");
#endif
    /* Main's one stack, in its one region; a worker's GS_MAX_STACKS. */
    gs_rt_init(0, NULL, 1, 1, GS_MAX_STACKS);
    /* Rollback is one spawn transaction, never an actor sweep. In particular,
       INT64_MIN cannot collide with and revoke an unrelated queue claim. */
    uint8_t pointer_ok;
    int64_t pointer_value = 7, pointer_out = 0;
    gs_shared_cap queue_owner;
    gs_shared_cap queue_pointer = gs_shared_pointer_alloc(&pointer_value, sizeof pointer_value,
        &queue_owner, &pointer_ok, __FILE__, __LINE__);
    check(pointer_ok, "allocate rollback queue pointer");
    gs_shared_pointer_queue(queue_pointer, __FILE__, __LINE__);
    gs_shared_worker_cleanup(NULL, INT64_MIN);
    gs_shared_pointer_copy(queue_pointer, &pointer_out, sizeof pointer_out, __FILE__, __LINE__);
    check(pointer_out == pointer_value, "rollback actor cannot revoke queue claim");
    gs_shared_pointer_adopt(queue_pointer, __FILE__, __LINE__);
    gs_shared_pointer_release(queue_pointer, __FILE__, __LINE__);
    check(gs_shared_close(queue_owner, __FILE__, __LINE__), "close rollback queue owner");

    gs_shared_cap rollback_owner;
    gs_shared_cap original = gs_shared_pointer_alloc(&pointer_value, sizeof pointer_value,
        &rollback_owner, &pointer_ok, __FILE__, __LINE__);
    check(pointer_ok, "allocate spawn rollback pointer");
    gs_shared_cap packet = gs_shared_handoff(original, 0, __FILE__, __LINE__);
    void *leases = gs_shared_pending_take();
    check(gs_shared_worker_commit(leases, 123), "commit spawn rollback pointer");
    gs_shared_worker_rollback(leases);
    pointer_out = 0;
    gs_shared_pointer_copy(original, &pointer_out, sizeof pointer_out, __FILE__, __LINE__);
    check(pointer_out == pointer_value, "spawn rollback preserves caller claim");
    gs_shared_pointer_release(original, __FILE__, __LINE__);
    check(gs_shared_close(rollback_owner, __FILE__, __LINE__), "close spawn rollback owner");

    gs_shared_cap atomic_owner;
    original = gs_shared_pointer_alloc(&pointer_value, sizeof pointer_value,
        &atomic_owner, &pointer_ok, __FILE__, __LINE__);
    check(pointer_ok, "allocate atomic commit pointer");
    gs_shared_cap first = gs_shared_handoff(original, 0, __FILE__, __LINE__);
    gs_shared_cap second = gs_shared_handoff(original, 0, __FILE__, __LINE__);
    leases = gs_shared_pending_take();
    gs_shared_lease *lease = (gs_shared_lease *)leases;
    check(lease && lease->next, "two claims in commit transaction");
    /* Corrupt the later-validated claim to prove preflight does not mutate
       the valid prefix. Restore it before rollback so cleanup remains a
       separate, valid operation. */
    gs_mutex_lock(&gs_shared_mutex);
    gs_shared_record *first_claim = gs_shared_at(first.slot);
    gs_shared_record *second_claim = gs_shared_at(second.slot);
    first_claim->actor = 777;
    gs_mutex_unlock(&gs_shared_mutex);
    check(!gs_shared_worker_commit(leases, 123), "commit rejects invalid transaction");
    gs_mutex_lock(&gs_shared_mutex);
    check(second_claim->actor == GS_SHARED_PENDING_ACTOR,
          "failed commit leaves valid prefix pending");
    first_claim->actor = GS_SHARED_PENDING_ACTOR;
    gs_mutex_unlock(&gs_shared_mutex);
    gs_shared_worker_rollback(leases);
    gs_shared_pointer_release(original, __FILE__, __LINE__);
    check(gs_shared_close(atomic_owner, __FILE__, __LINE__), "close atomic commit owner");
    check(gs_hardware_threads() >= 1, "hardware_threads() reports at least one worker");
    GS(0)->top[0] = 99;
    check_channel_lifecycle();
    long allocations = counter_add(&live_allocations, 0);
    long regions = counter_add(&live_regions, 0);
#ifdef _WIN32
    DWORD handles_before, handles_after;
    check(GetProcessHandleCount(GetCurrentProcess(), &handles_before), "read handle count");
#endif
    int64_t oldest = -1, previous = -1;
    for (int round = 0; round < 64; ++round) {
        int64_t ids[8];
        for (int i = 0; i < 8; ++i) {
            int64_t stamp = round * 8 + i;
            ids[i] = gs_thread_spawn(exercise_stacks, &stamp, sizeof(stamp), 0);
            check(ids[i] > previous, "thread IDs are never reused");
            previous = ids[i];
            if (oldest < 0) oldest = ids[i];
        }
        if (round % 2 == 0) {
            for (int i = 7; i >= 0; --i) gs_thread_wait(ids[i], NULL, NULL, __FILE__, __LINE__);
        } else {
            wait_quiescent();
        }
        check_baseline(allocations, regions);
        gs_thread_wait(oldest, NULL, NULL, __FILE__, __LINE__);
    }

    int64_t stamp = 42;
    int64_t parent = gs_thread_spawn(spawning_worker, &stamp, sizeof(stamp), 0);
    gs_thread_wait(parent, NULL, NULL, __FILE__, __LINE__);
    gs_mutex_lock(&test_mutex);
    int64_t child = descendant_id;
    gate_open = 1;
    gs_cond_broadcast(&test_cond);
    gs_mutex_unlock(&test_mutex);
    gs_thread_wait(child, NULL, NULL, __FILE__, __LINE__);
    check_baseline(allocations, regions);
    gate_open = 0;

    int64_t target = gs_thread_spawn(gated_worker, &stamp, sizeof(stamp), 0);
    int64_t waiter_a = gs_thread_spawn(waiting_worker, &target, sizeof(target), 0);
    int64_t waiter_b = gs_thread_spawn(waiting_worker, &target, sizeof(target), 0);
    gs_mutex_lock(&test_mutex);
    while (waiters_ready != 2) gs_cond_wait(&test_cond, &test_mutex);
    gate_open = 1;
    gs_cond_broadcast(&test_cond);
    gs_mutex_unlock(&test_mutex);
    gs_thread_wait(target, NULL, NULL, __FILE__, __LINE__);
    gs_thread_wait(waiter_a, NULL, NULL, __FILE__, __LINE__);
    gs_thread_wait(waiter_b, NULL, NULL, __FILE__, __LINE__);
    check_baseline(allocations, regions);

    for (int round = 0; round < 16; ++round) {
        int64_t ids[8];
        for (int i = 0; i < 8; ++i) {
            int64_t seed = round * 8 + i;
            ids[i] = gs_thread_spawn(i % 4 == 3 ? exercise_stacks : aborting_worker, &seed,
                                     sizeof(seed), 1);
        }
        if (round % 2 == 0) wait_quiescent();
        for (int i = 0; i < 8; ++i) {
            check(gs_thread_wait(ids[i], NULL, NULL, __FILE__, __LINE__) == (i % 4 == 3),
                  "thread_wait tells an aborted contained worker from a returned one");
            uint8_t *msg;
            int64_t len;
            static const char want[] = "assert failed (";
            check(gs_thread_wait(ids[i], &msg, &len, __FILE__, __LINE__) == (i % 4 == 3),
                  "a repeated wait gives the same answer");
            check(i % 4 == 3 ? !msg && len == 0
                             : msg && len > (int64_t)sizeof want &&
                               !memcmp(msg, want, sizeof want - 1) && msg[len - 1] == ')',
                  "the first wait to ask takes the abort's message, and a return has none");
            gs_free_msg(msg);
            check(gs_thread_wait(ids[i], &msg, &len, __FILE__, __LINE__) == (i % 4 == 3) &&
                  !msg && len == 0, "a later wait still answers, but gets no message");
        }
        /* The two records of which workers aborted (gs_aborted_add) stay
           for the program's lifetime. */
        check_baseline(allocations + 2, regions);
    }
    check_completion_visibility();
    check_baseline(allocations + 2, regions);
    /* A message no wait takes stays until the program ends. */
    int64_t bad = gs_thread_spawn(bad_waiting_worker, &stamp, sizeof(stamp), 1);
    check(!gs_thread_wait(bad, NULL, NULL, __FILE__, __LINE__), "a contained worker aborts in thread_wait");
    check(gs_thread_wait(target, NULL, NULL, __FILE__, __LINE__), "a plain worker that returned waits true");
    check_baseline(allocations + 3, regions);
#ifdef _WIN32
    check(GetProcessHandleCount(GetCurrentProcess(), &handles_after), "read handle count");
    check(handles_after == handles_before, "native thread handles released");
#endif
    /* The main program's end (goose_exit): its stack block and globals
       instance (main has none here) as a worker's end releases them, then
       gs_rt_stop, which takes the aborted workers' records (the message
       above among them), main's regions and the fault handling, so that a
       program can start again in the process and end as cleanly. */
    int owns_signal_stack = 0;
#ifndef _WIN32
    owns_signal_stack = gs_sigstack != NULL;
#endif
    gs_thread_release();
    gs_release_regions();
    check(counter_add(&live_allocations, 0) == allocations + 1 - owns_signal_stack,
          "thread and region release account for the owned signal stack and abort records");
    gs_rt_stop();
    /* Shared generation slabs and the empty channel slot table remain for the process lifetime. */
    check(gs_shared_slabs[0] != NULL, "shared registry slab survives program stop");
    check(gs_channels != NULL && gs_nchannels == 0 && gs_channels[0] == NULL &&
          gs_channel_context == NULL && gs_channel_pending == NULL,
          "only the empty channel slot table survives program stop");
    check(counter_add(&live_allocations, 0) == 2,
          "stopping retains only the shared slab and empty channel slot table");
    check(counter_add(&live_regions, 0) == 0, "stopping releases main's reservation");
#ifndef _WIN32
    struct sigaction after;
    check(!sigaction(SIGSEGV, NULL, &after) && after.sa_sigaction == before.sa_sigaction,
          "stopping restores the fault handling the runtime found");
#endif
    gs_rt_init(0, NULL, 1, 1, GS_MAX_STACKS);
    check(gs_nregions == 1, "a program starts again after a stop");
    GS(0)->top[0] = 99;
    allocations = counter_add(&live_allocations, 0);
    regions = counter_add(&live_regions, 0);
    int64_t again = gs_thread_spawn(aborting_worker, &stamp, sizeof(stamp), 1);
    check(!gs_thread_wait(again, NULL, NULL, __FILE__, __LINE__),
          "a worker of the program started again runs, and its abort is recorded");
    check_baseline(allocations + 3, regions);
    gs_thread_release();
    gs_rt_stop();
    check(counter_add(&live_allocations, 0) == 2 && counter_add(&live_regions, 0) == 0,
          "the program started again ends as cleanly");
    puts("runtime thread cleanup ok");
    return 0;
}
