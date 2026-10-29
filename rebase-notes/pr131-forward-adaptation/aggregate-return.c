#include <stdint.h>
#include <stdio.h>
typedef int64_t i64 __attribute__((aligned(1)));
struct E { uint8_t tag; union { struct { i64 n; } a; struct { i64 s; } b; } u; };
static struct E result;
__attribute__((noinline)) static void set(void) { result.tag=1; result.u.b.s=3; }
static struct E get(void) { set(); return result; }
int main(void) { struct E e; ((volatile unsigned char *)&e)[8]=0x98; e=get(); printf("%lld\n", (long long)e.u.b.s); }
