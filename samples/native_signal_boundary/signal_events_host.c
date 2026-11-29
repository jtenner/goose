#define _POSIX_C_SOURCE 200809L
#include <errno.h>
#include <signal.h>
#include <stddef.h>

#include "signal_events.h"

static volatile sig_atomic_t event_pending;

static void handler_body(int signal_number) {
    (void)signal_number;
    event_pending = 1;
}

static void handler(int signal_number) {
    int saved_errno = errno;
    goose_signal_token previous = goose_signal_enter();

    handler_body(signal_number);

    goose_signal_leave(previous);
    errno = saved_errno;
}

int main(int argc, char **argv) {
    goose_init(argc, argv);

    struct sigaction action = {0};
    action.sa_handler = handler;
    if (sigemptyset(&action.sa_mask) || sigaction(SIGUSR1, &action, NULL) || raise(SIGUSR1))
        return 1;

    /* This runs after the handler has returned to the idle C host. */
    if (event_pending) on_event();

    goose_exit();
    return event_pending ? 0 : 1;
}
