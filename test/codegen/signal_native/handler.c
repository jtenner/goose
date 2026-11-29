#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <signal.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include "goose.h"

typedef int64_t (*entry_fn)(int64_t);
_Static_assert(ATOMIC_POINTER_LOCK_FREE == 2, "the test's handler needs a lock-free target");
static _Atomic(entry_fn) marked_target;
static volatile sig_atomic_t mode;
static volatile sig_atomic_t saw_inner;
static volatile sig_atomic_t saw_outer;

static void unexpected_cleanup(void) {
    static const char text[] = "unexpected atexit cleanup\n";
    (void)write(STDOUT_FILENO, text, sizeof(text) - 1);
}

void signal_test_record_entry(void) {
    static const char text[] = "unexpected Goose entry or defer\n";
    (void)write(STDOUT_FILENO, text, sizeof(text) - 1);
    _Exit(51);
}

static void inner_handler(int signal_number) {
    (void)signal_number;
    int saved_errno = errno;
    goose_signal_token previous = goose_signal_enter();
    if (errno != saved_errno) _Exit(52);
    saw_inner = 1;
    errno = ENOMEM;
    goose_signal_leave(previous);
    if (errno != ENOMEM) _Exit(53);
    errno = saved_errno;
}

static void handler_body(int signal_number) {
    (void)signal_number;
    if (mode == 1) atomic_load_explicit(&marked_target, memory_order_relaxed)(99);
    if (raise(SIGUSR2) != 0 || !saw_inner) _Exit(54);
    if (mode == 2) atomic_load_explicit(&marked_target, memory_order_relaxed)(99);
    saw_outer = 1;
}

static void outer_handler(int signal_number) {
    int saved_errno = errno;
    goose_signal_token previous = goose_signal_enter();
    if (errno != saved_errno) _Exit(55);
    handler_body(signal_number);
    errno = ERANGE;
    goose_signal_leave(previous);
    if (errno != ERANGE) _Exit(56);
    errno = saved_errno;
}

int64_t signal_test_run(int64_t requested, uint64_t address, int64_t input) {
    entry_fn target = (entry_fn)(uintptr_t)address;
    struct sigaction action = {0}, old_outer, old_inner;
    if (sigemptyset(&action.sa_mask)) return -1;
    action.sa_handler = inner_handler;
    if (sigaction(SIGUSR2, &action, &old_inner)) return -2;
    action.sa_handler = outer_handler;
    if (sigaction(SIGUSR1, &action, &old_outer)) return -3;
    mode = (sig_atomic_t)requested;
    saw_inner = saw_outer = 0;
    atomic_store_explicit(&marked_target, target, memory_order_relaxed);
    if (requested) {
        const char *path = getenv("GOOSE_TEST_SIGNAL_STREAM");
        FILE *stream = path ? fopen(path, "w") : NULL;
        if (!stream || atexit(unexpected_cleanup)) return -4;
        /* The Goose runtime unbuffers stdout. An ordinary panic or JIT
           recovery would still flush this separately buffered file. */
        fputs("unexpected stdio flush", stream);
    }
    if (raise(SIGUSR1) || !saw_outer || !saw_inner) return -5;
    if (sigaction(SIGUSR1, &old_outer, NULL) || sigaction(SIGUSR2, &old_inner, NULL)) return -6;
    return target(input);
}
