#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "signal_boundary_exports.h"

int64_t signal_test_run(int64_t mode, uint64_t address, int64_t input);
static int marked[2], resume[2];

static void blocking_handler(int signal_number) {
    (void)signal_number;
    int saved_errno = errno;
    goose_signal_token previous = goose_signal_enter();
    char byte = 'x';
    if (write(marked[1], &byte, 1) != 1 || read(resume[0], &byte, 1) != 1) _Exit(61);
    goose_signal_leave(previous);
    errno = saved_errno;
}

static void *raise_on_worker(void *arg) {
    (void)arg;
    if (raise(SIGUSR1)) _Exit(62);
    return NULL;
}

static int test_isolation(void) {
    struct sigaction action = {0};
    action.sa_handler = blocking_handler;
    if (pipe(marked) || pipe(resume) || sigemptyset(&action.sa_mask) ||
        sigaction(SIGUSR1, &action, NULL)) return 63;
    pthread_t worker;
    if (pthread_create(&worker, NULL, raise_on_worker, NULL)) return 64;
    char byte;
    if (read(marked[0], &byte, 1) != 1 || signal_leaf(41) != 42) return 65;
    if (write(resume[1], &byte, 1) != 1 || pthread_join(worker, NULL)) return 66;
    puts("thread isolation");
    return 0;
}

int main(int argc, char **argv) {
    if (argc != 2) return 67;
    if (!strcmp(argv[1], "early")) {
        signal_test_run(1, (uintptr_t)&signal_leaf, 41);
        return 68;
    }

    goose_init(0, NULL);
    if (!strcmp(argv[1], "idle")) {
        signal_test_run(1, (uintptr_t)&signal_leaf, 41);
        return 69;
    }
    if (!strcmp(argv[1], "isolation")) {
        int status = test_isolation();
        goose_exit();
        return status;
    }
    if (signal_test_run(0, (uintptr_t)&signal_leaf, 41) != 42 || signal_leaf(41) != 42)
        return 70;
    puts("resumed idle exports");
    goose_exit();
    return 0;
}
