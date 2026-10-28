/* C-only layouts for the shared SysV classifier. Both compilers read this. */
typedef struct { uint64_t x : 5; uint64_t z : 59; double y; } R5Bits;
typedef union {
    struct { int64_t x; double y; } mixed;
    double floats[2];
} R5Union;
