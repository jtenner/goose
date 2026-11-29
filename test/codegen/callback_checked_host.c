#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#else
#include <pthread.h>
#endif

#include "callback_checked.h"

static int mode;

int64_t callback_mode(void) { return mode; }
int64_t callback_nested(int64_t n) { return callback_leaf(n); }
int64_t callback_unselected(int64_t n) { return callback_leaf(n); }

int64_t callback_bridge(int64_t n) {
    if (mode == 1) return callback_leaf(n);
    if (mode == 2) return callback_bad_global();
    if (mode == 3) return callback_nonlocal();
    if (mode == 4) {
        gs_i64 len;
        callback_slice(&len);
        return len;
    }
    if (mode == 5) return callback_bad_table();
    WideCallbackResult_g r = callback_middle(n);
    gs_i64 data[] = {2, 3};
    callback_touch((sl_i64){data, 2}, &r);
    return r.first_g + r.second_g + data[0] + callback_leaf(n);
}

#ifdef _WIN32
static DWORD WINAPI foreign_callback(LPVOID arg)
#else
static void *foreign_callback(void *arg)
#endif
{
    (void)arg;
    callback_leaf(0);
    return 0;
}

int main(int argc, char **argv) {
    const char *test = argc > 1 ? argv[1] : "";
    if (!strcmp(test, "early")) {
        callback_leaf(0);
        return 0;
    }
    if (!strcmp(test, "init")) mode = 1;
    if (!strcmp(test, "global")) mode = 2;
    if (!strcmp(test, "nonlocal")) mode = 3;
    if (!strcmp(test, "slice")) mode = 4;
    if (!strcmp(test, "table")) mode = 5;
    goose_init(argc, argv);
    if (!strcmp(test, "foreign")) {
#ifdef _WIN32
        HANDLE thread = CreateThread(NULL, 0, foreign_callback, NULL, 0, NULL);
        if (!thread) return 2;
        WaitForSingleObject(thread, INFINITE);
        CloseHandle(thread);
#else
        pthread_t thread;
        if (pthread_create(&thread, NULL, foreign_callback, NULL)) return 2;
        pthread_join(thread, NULL);
#endif
        return 0;
    }
    if (mode || !strcmp(test, "unselected")) {
        callback_exercise(-1);
        return 0;
    }
    printf("resumed %lld\n", (long long)callback_exercise(14));
    callback_pending(73);
    gs_i64 len;
    const uint8_t *slice = callback_slice(&len);
    printf("idle %lld %lld %.*s\n", (long long)callback_bad_global(),
           (long long)callback_nonlocal(), (int)len, (const char *)slice);
    callback_write_table();
    printf("updated table %lld\n", (long long)callback_bad_table());
    goose_exit();
    return 0;
}
