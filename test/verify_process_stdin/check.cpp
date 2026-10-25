// Linux ELF focused check. Build the real process.cpp and subprocess.h.
// Link wrappers below never spawn a child, read a pipe, or wait for a process.
#include "includes.h"
#include "process.h"
#include "progress.h"
#include <fcntl.h>
#include <spawn.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>

namespace {
int pipe_count = 0;
int stdin_writer = -1;
int stdout_reader = -1;
int spawn_calls = 0;
int read_calls = 0;
int wait_calls = 0;
bool open_at_read = false;
bool blocking_at_read = false;
bool closed_at_wait = false;
struct stat stdin_identity = {};
struct stat stdout_identity = {};
constexpr pid_t fake_pid = 123456;

void require(bool condition, const char *message) {
    if (!condition) {
        fprintf(stderr, "HARNESS ERROR: %s\n", message);
        _Exit(2);
    }
}

void record_pipe(int fds[2]) {
    ++pipe_count;
    if (pipe_count == 1) {
        stdin_writer = fds[1];
        require(fstat(stdin_writer, &stdin_identity) == 0, "cannot identify stdin pipe");
    }
    if (pipe_count == 2) {
        stdout_reader = fds[0];
        require(fstat(stdout_reader, &stdout_identity) == 0, "cannot identify stdout pipe");
    }
    require(pipe_count <= 2, "unexpected extra pipe");
}
}

extern "C" int __real_pipe2(int[2], int);
extern "C" int __real_pipe(int[2]);
extern "C" int __wrap_pipe2(int fds[2], int flags) {
    int result = __real_pipe2(fds, flags);
    if (result == 0) record_pipe(fds);
    return result;
}
extern "C" int __wrap_pipe(int fds[2]) {
    int result = __real_pipe(fds);
    if (result == 0) record_pipe(fds);
    return result;
}
extern "C" int __wrap_posix_spawnp(pid_t *pid, const char *,
        const posix_spawn_file_actions_t *, const posix_spawnattr_t *,
        char *const[], char *const[]) {
    require(++spawn_calls == 1 && pipe_count == 2, "unexpected spawn path");
    *pid = fake_pid;
    puts("spawn: intercepted; no child started");
    return 0;
}
extern "C" int __wrap_posix_spawn(pid_t *pid, const char *path,
        const posix_spawn_file_actions_t *actions, const posix_spawnattr_t *attr,
        char *const argv[], char *const env[]) {
    return __wrap_posix_spawnp(pid, path, actions, attr, argv, env);
}
// Refuse the other backend, even if the platform configuration changes.
extern "C" pid_t __wrap_fork() {
    require(false, "fork backend is outside this check");
    return -1;
}
extern "C" int __wrap_kill(pid_t, int) {
    require(false, "synthetic process must never receive a real signal");
    return -1;
}
extern "C" ssize_t __wrap_read(int fd, void *, size_t) {
    require(++read_calls == 1 && fd == stdout_reader, "unexpected read");
    open_at_read = fcntl(stdin_writer, F_GETFD) != -1;
    struct stat identity = {};
    if (open_at_read) {
        require(fstat(stdin_writer, &identity) == 0 &&
                identity.st_dev == stdin_identity.st_dev &&
                identity.st_ino == stdin_identity.st_ino, "stdin descriptor was reused");
    }
    require(fstat(fd, &identity) == 0 &&
            identity.st_dev == stdout_identity.st_dev &&
            identity.st_ino == stdout_identity.st_ino, "stdout descriptor was reused");
    int flags = fcntl(fd, F_GETFL);
    require(flags != -1, "stdout descriptor missing");
    blocking_at_read = (flags & O_NONBLOCK) == 0;
    printf("first stdout read: stdin writer %s; output descriptor %s\n",
           open_at_read ? "OPEN" : "CLOSED",
           blocking_at_read ? "BLOCKING" : "NONBLOCKING");
    // Artificial EOF lets the wrapper reach join. This is not a child result.
    puts("read: intercepted; return synthetic EOF without reading a pipe");
    return 0;
}
extern "C" pid_t __wrap_waitpid(pid_t pid, int *status, int options) {
    require(++wait_calls == 1 && pid == fake_pid && options == 0,
            "unexpected wait");
    errno = 0;
    closed_at_wait = fcntl(stdin_writer, F_GETFD) == -1 && errno == EBADF;
    *status = 0;
    printf("join wait: intercepted; stdin writer %s\n",
           closed_at_wait ? "CLOSED" : "OPEN");
    return pid;
}

// Progress does not affect pipe ownership. Do not start a progress thread.
namespace goose {
ProgressStep::ProgressStep(const string &, bool) {}
ProgressStep::~ProgressStep() {}
void ProgressOutput(const char *, size_t) {}
}

int main() {
    for (int fd = 0; fd <= 2; ++fd)
        require(fcntl(fd, F_GETFD) != -1, "standard descriptors must be open");
    auto result = goose::RunProcess({"not-a-real-child"});
    require(spawn_calls == 1 && read_calls == 1 && wait_calls == 1,
            "required path was not covered");
    require(result.started && result.code == 0 && result.output.empty(),
            "unexpected synthetic result");
    require(closed_at_wait, "join did not close stdin before wait");
    puts("control: real join closes stdin before intercepted wait: PASS");
    if (open_at_read && blocking_at_read) {
        puts("unused stdin closed before blocking output read: FAIL (defect present)");
        return 1;
    }
    puts("unused stdin closed before blocking output read: PASS");
    return 0;
}
