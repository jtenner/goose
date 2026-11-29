/* Native signal-handler boundary. The compiler also embeds these declarations
   in generated C, goose.h, and the C host's export header. */
#ifndef GOOSE_SIGNAL_H
#define GOOSE_SIGNAL_H

#if defined(__linux__) && defined(__x86_64__) && defined(__LP64__) && \
    (defined(GS_EMBEDDED_JIT) || (defined(__GNUC__) && !defined(__TINYC__)))
#define GOOSE_HAS_SIGNAL_BOUNDARY 1

#ifdef __cplusplus
extern "C" {
#endif

typedef unsigned int goose_signal_token;
goose_signal_token goose_signal_enter(void);
void goose_signal_leave(goose_signal_token previous);

#ifdef __cplusplus
}
#endif
#endif

#endif
