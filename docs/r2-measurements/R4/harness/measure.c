#define _GNU_SOURCE
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/resource.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

static long long ns(struct timespec t) { return (long long)t.tv_sec * 1000000000 + t.tv_nsec; }
int main(int argc, char **argv) {
    if (argc < 3) return 125;
    struct timespec a, b;
    struct rusage usage;
    clock_gettime(CLOCK_MONOTONIC, &a);
    pid_t pid = fork();
    if (pid == 0) { execv(argv[2], argv + 2); perror("execv"); _exit(127); }
    if (pid < 0) { perror("fork"); return 125; }
    int status;
    while (wait4(pid, &status, 0, &usage) < 0) if (errno != EINTR) return 125;
    clock_gettime(CLOCK_MONOTONIC, &b);
    int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
    FILE *file = fopen(argv[1], "w");
    if (!file) return 125;
    fprintf(file, "{\"exit_status\":%d,\"wall_ns\":%lld,\"user_us\":%lld,\"system_us\":%lld,\"peak_rss_kib\":%ld,\"minor_faults\":%ld,\"major_faults\":%ld}\n", code, ns(b) - ns(a), (long long)usage.ru_utime.tv_sec * 1000000 + usage.ru_utime.tv_usec, (long long)usage.ru_stime.tv_sec * 1000000 + usage.ru_stime.tv_usec, usage.ru_maxrss, usage.ru_minflt, usage.ru_majflt);
    fclose(file);
    return code;
}
