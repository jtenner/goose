// Goose compiler — the builtin function table. Builtins are ordinary
// functions reachable both as f(a, b) and, per UFCS, as a.f(b); the entries
// flagged BF_MEMBER are the array operations (§3.3, §5.4), which resolution
// tries before user functions at a.f() sites (§7.1) — their receiver is
// simply the first argument. BF_PROPERTY entries (.len/.cap) are field-like
// accesses, not calls.
//
// The table is one X-macro so the enum, name, arity, receiver rules,
// signature and the arrays a builtin grows or shrinks can never drift apart.
// The checking code in typecheck_builtins.h (CheckBuiltin) works from all of
// them; an entry whose arguments or result a signature cannot express
// (polymorphic arguments, explicit type arguments, kind-dependent forms) has
// "" for that part and gets dedicated code there, dispatched on the enum.
//
// Signature characters, applying to the arguments after the receiver for
// members: i int, e construct one element of the receiver's element type, a
// an array/slice of that element type; an e or an a also gives a pending
// `var x = []` receiver its element type (§4.2). Return characters: i int,
// e element value, r reference to an element, s slice of elements (a slice
// pool's, rooted at the receiver like r).
//
// `grows` is what the builtin does to the array it grows, as a diagnostic
// about the growth says it (§1.3(4)) -- "push into" for push -- or "" where
// it grows none. That array is the receiver, or under BF_OUTARG the `out`
// array a call may pass as its second argument.
#pragma once

namespace goose {

enum BuiltinFlags {
    BF_MEMBER    = 1 << 0,  // First argument is an array receiver.
    BF_PROPERTY  = 1 << 1,  // .name access, not a call.
    BF_TYARGS    = 1 << 2,  // Takes an explicit <T> list.
    BF_WRITE     = 1 << 3,  // Receiver needs writable provenance (§9.5).
    BF_REUSABLE  = 1 << 4,  // Receiver must be a reusable pool of slots (§5.4).
    BF_SHRINKS   = 1 << 5,  // May shrink its receiver (§5.1, §5.2).
    BF_SLICEPOOL = 1 << 6,  // Receiver must be a reusable[] pool of slices (§5.4).
    BF_OUTARG    = 1 << 7,  // Grows its second argument, an `out` array.
};

// Receiver kind masks (members only): which array flavors have the member.
enum BuiltinRecv {
    BR_FIXED = 1 << 0, BR_VAR = 1 << 1, BR_LIMITED = 1 << 2,
    BR_GROW = 1 << 3, BR_GROWSHRINK = 1 << 4, BR_SLICE = 1 << 5,
    BR_ANY = BR_FIXED | BR_VAR | BR_LIMITED | BR_GROW | BR_GROWSHRINK | BR_SLICE,
    BR_GROWABLE = BR_LIMITED | BR_GROW | BR_GROWSHRINK,
    // Array kinds `index_of` accepts (§3.3): fixed strides once the element
    // type is fixed-size, which the check requires on top of this.
    BR_INDEXABLE = BR_FIXED | BR_LIMITED | BR_GROW | BR_GROWSHRINK,
    // A grow-only array shrinks too, where the checker can see that nothing is
    // rooted in it (§5.1, CheckGrowShrink in typecheck_builtins.h).
    BR_SHRINKABLE = BR_LIMITED | BR_GROWSHRINK | BR_GROW,
};

// The receiver kind of a (dereferenced) type: one BR_ bit for an array
// or slice, nothing for any other type.
inline int RecvKindOf(TypeExpr *t) {
    if (t->kind == TY_SLICE) return BR_SLICE;
    if (t->kind != TY_ARRAY) return 0;
    switch (t->arr->akind) {
        case A_FIXED:      return BR_FIXED;
        case A_VAR:        return BR_VAR;
        case A_LIMITED:    return BR_LIMITED;
        case A_GROW:       return BR_GROW;
        case A_GROWSHRINK: return BR_GROWSHRINK;
    }
    return 0;
}

//        enum            name                min max  args  rets recv            grows          flags
#define BUILTINS \
    F(B_SHARED_POINTER_ALLOC, "shared_pointer_alloc", 1, 3, "", "", 0, "", BF_TYARGS) \
    F(B_SHARED_POINTER_COPY, "shared_pointer_copy", 1, 1, "", "", 0, "", 0) \
    F(B_SHARED_POINTER_STORE, "shared_pointer_store", 2, 2, "", "", 0, "", 0) \
    F(B_SHARED_POINTER_RETAIN, "shared_pointer_retain", 1, 1, "", "", 0, "", 0) \
    F(B_SHARED_POINTER_RELEASE, "shared_pointer_release", 1, 1, "", "", 0, "", 0) \
    F(B_SIMD_SPLAT, "__simd_splat", 1, 1, "", "", 0, "", BF_TYARGS) \
    F(B_SIMD_LOAD, "__simd_load", 2, 2, "", "", 0, "", BF_TYARGS) \
    F(B_SIMD_STORE, "__simd_store", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_SIMD_SHUFFLE, "__simd_shuffle", 2, 65, "", "", 0, "", BF_TYARGS) \
    F(B_SHARED_MAP, "shared_map_readonly", 2, 2, "", "", 0, "", 0) \
    F(B_SHARED_ADVICE, "shared_page_advice", 4, 4, "", "", 0, "", 0) \
    F(B_MEMORY_READ_BYTES, "memory_read_bytes", 3, 3, "", "", 0, "", 0) \
    F(B_MEMORY_WRITE_BYTES, "memory_write_bytes", 3, 3, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC32, "shared_atomic_u32", 3, 3, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC64, "shared_atomic_u64", 3, 3, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC_ARRAY32, "shared_atomic_array_u32", 4, 4, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC_ARRAY64, "shared_atomic_array_u64", 4, 4, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC_VIEW32, "shared_atomic_view_u32", 2, 2, "", "", 0, "", 0) \
    F(B_SHARED_ATOMIC_VIEW64, "shared_atomic_view_u64", 2, 2, "", "", 0, "", 0) \
    F(B_ATOMIC_LOCKFREE, "atomic_is_lock_free", 1, 1, "", "", 0, "", 0) \
    F(B_ATOMIC_LOAD, "atomic_load", 2, 2, "", "", 0, "", 0) \
    F(B_ATOMIC_STORE, "atomic_store", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_EXCHANGE, "atomic_exchange", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_ADD, "atomic_fetch_add", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_SUB, "atomic_fetch_sub", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_AND, "atomic_fetch_and", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_OR, "atomic_fetch_or", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_XOR, "atomic_fetch_xor", 3, 3, "", "", 0, "", 0) \
    F(B_ATOMIC_CAS, "atomic_compare_exchange", 5, 5, "", "", 0, "", 0) \
    F(B_UNSAFE_PTR_FROM_HANDLE, "unsafe_ptr_from_handle", 1, 1, "", "", 0, "", 0) \
    F(B_UNSAFE_HANDLE_FROM_PTR, "unsafe_handle_from_ptr", 1, 1, "", "", 0, "", 0) \
    F(B_UNSAFE_PTR_ADD, "unsafe_ptr_add", 2, 2, "", "", 0, "", 0) \
    F(B_UNSAFE_LOAD, "unsafe_load", 2, 2, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_STORE, "unsafe_store", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_LOCKFREE, "unsafe_atomic_is_lock_free", 0, 0, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_LOAD, "unsafe_atomic_load", 2, 2, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_STORE, "unsafe_atomic_store", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_ADD, "unsafe_atomic_fetch_add", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_SUB, "unsafe_atomic_fetch_sub", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_EXCHANGE, "unsafe_atomic_exchange", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_AND, "unsafe_atomic_fetch_and", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_OR, "unsafe_atomic_fetch_or", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_XOR, "unsafe_atomic_fetch_xor", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_UNSAFE_ATOMIC_CAS, "unsafe_atomic_compare_exchange", 5, 5, "", "", 0, "", BF_TYARGS) \
    F(B_SHARED_ALLOC, "shared_alloc", 1, 1, "", "", 0, "", 0) \
    F(B_SHARED_VIEW, "shared_view", 3, 3, "", "", 0, "", 0) \
    F(B_SHARED_CLOSE, "shared_close", 1, 1, "", "", 0, "", 0) \
    F(B_SHARED_SIZE, "shared_size", 1, 1, "", "", 0, "", 0) \
    F(B_SHARED_BORROW, "shared_borrow", 1, 3, "", "", 0, "", 0) \
    F(B_SHARED_RELEASE, "shared_release", 1, 1, "", "", 0, "", 0) \
    F(B_MEMORY_READ, "memory_read", 3, 3, "", "", 0, "", BF_TYARGS) \
    F(B_MEMORY_WRITE, "memory_write", 4, 4, "", "", 0, "", BF_TYARGS) \
    F(B_MEMORY_COPY, "memory_copy", 5, 5, "", "", 0, "", 0) \
    F(B_PAGE_SIZE, "page_size", 0, 0, "", "", 0, "", 0) \
    F(B_PAGE_ALLOCATE, "page_allocate", 1, 1, "", "", 0, "", 0) \
    F(B_PAGE_RESERVE, "page_reserve", 1, 1, "", "", 0, "", 0) \
    F(B_PAGE_COMMIT, "page_commit", 4, 4, "", "", 0, "", 0) \
    F(B_PAGE_PROTECT, "page_protect", 4, 4, "", "", 0, "", 0) \
    F(B_PAGE_DECOMMIT, "page_decommit", 3, 3, "", "", 0, "", 0) \
    F(B_PAGE_PUBLISH, "page_publish", 3, 3, "", "", 0, "", 0) \
    F(B_PAGE_BORROW, "page_borrow", 4, 4, "", "", 0, "", BF_TYARGS) \
    F(B_PAGE_EXEC_LEASE, "page_exec_lease", 3, 3, "", "", 0, "", 0) \
    F(B_UNSAFE_PAGE_ADDRESS, "unsafe_page_address", 2, 2, "", "", 0, "", 0) \
    F(B_UNSAFE_PAGE_SLICE, "unsafe_page_slice", 2, 2, "", "", 0, "", BF_TYARGS) \
    F(B_LOCALITY_LOAD, "locality_load", 1, 1, "", "", 0, "", 0) \
    F(B_LOCALITY_ENTRY, "locality_entry", 2, 2, "", "", 0, "", 0) \
    F(B_LOCALITY_MANIFEST, "locality_manifest", 1, 1, "", "", 0, "", 0) \
    F(B_UNSAFE_LOCALITY_BASE, "unsafe_locality_base", 1, 1, "", "", 0, "", 0) \
    F(B_PRINT,            "print",            0, 99,   "",   "",  0,              "",            0) \
    F(B_STR,              "str",              0, 99,   "",   "",  0,              "",            0) \
    F(B_FORMAT,           "format",           1, 99,   "",   "",  BR_GROWABLE,    "format into", BF_MEMBER | BF_WRITE) \
    F(B_ASSERT,           "assert",           1,  1,   "",   "",  0,              "",            0) \
    F(B_ABORT,            "abort",            1,  1,   "",   "",  0,              "",            0) \
    F(B_EXIT,             "exit",             1,  1,   "",   "",  0,              "",            0) \
    F(B_HARDWARE_THREADS, "hardware_threads", 0,  0,   "",   "i", 0,              "",            0) \
    F(B_THREAD_SPAWN,     "thread_spawn",     1, 99,   "",   "i", 0,              "",            0) \
    F(B_THREAD_SPAWN_CONTAINED, "thread_spawn_contained", 1, 99, "", "i", 0,       "",            0) \
    F(B_THREAD_WAIT,      "thread_wait",      1,  2,   "",   "",  0,              "append to",   BF_OUTARG) \
    F(B_THREAD_SPAWN_JOIN, "thread_spawn_join", 1, 99, "", "", 0, "", 0) \
    F(B_THREAD_SPAWN_CONTAINED_JOIN, "thread_spawn_contained_join", 1, 99, "", "", 0, "", 0) \
    F(B_THREAD_JOIN,      "thread_join",      1, 2, "", "", 0, "append to", BF_OUTARG) \
    F(B_THREAD_CANCEL,    "thread_cancel",    1, 1, "", "b", 0, "", 0) \
    F(B_THREAD_CANCELLED, "thread_cancelled", 0, 0, "", "b", 0, "", 0) \
    F(B_CHANNEL,          "channel",          0, 1, "", "", 0, "", BF_TYARGS) \
    F(B_CHANNEL_SEND,     "channel_send",     2, 2, "", "b", 0, "", 0) \
    F(B_CHANNEL_TRY_SEND, "channel_try_send", 2, 2, "", "b", 0, "", 0) \
    F(B_CHANNEL_RECEIVE,  "channel_receive",  1, 1, "", "", 0, "", 0) \
    F(B_CHANNEL_TRY_RECEIVE, "channel_try_receive", 1, 1, "", "", 0, "", 0) \
    F(B_CHANNEL_CLOSE,    "channel_close",    1, 1, "", "b", 0, "", 0) \
    F(B_CHANNEL_WAIT_ANY, "channel_wait_any", 1, 99, "", "i", 0, "", 0) \
    F(B_QPUT,             "qput",             1,  1,   "",   "",  0,              "",            0) \
    F(B_QGET,             "qget",             0,  1,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_QPOLL,            "qpoll",            0,  0,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_QLIMIT,           "qlimit",           1,  1,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_DEFAULT,          "default",          0,  0,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_COPY,             "copy",             1,  1,   "",   "",  0,              "",            0) \
    F(B_MOVE_FROM,        "move_from",        2,  2,   "",   "",  BR_SLICE,       "",            BF_MEMBER | BF_WRITE) \
    F(B_TO_BYTES,         "to_bytes",         1,  2,   "",   "",  BR_ANY,         "append to",   BF_MEMBER | BF_OUTARG) \
    F(B_BYTES_OF,         "bytes_of",         1,  1,   "",   "",  BR_ANY,         "",            BF_MEMBER) \
    F(B_READ_RECORD_LE,   "read_record_le",   2,  2,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_FROM_BYTES,       "from_bytes",       1,  1,   "",   "",  0,              "",            BF_TYARGS) \
    F(B_EMBED_SHADER,     "embed_shader",     1, 99,   "",   "",  0,              "",            0) \
    F(B_EMBED_FILE,       "embed_file",       1,  1,   "",   "",  0,              "",            0) \
    F(B_FILE,             "src_file",         0,  0,   "",   "",  0,              "",            0) \
    F(B_LINE,             "src_line",         0,  0,   "",   "i", 0,              "",            0) \
    F(B_LEN,              "len",              1,  1,   "",   "i", BR_ANY,         "",            BF_MEMBER | BF_PROPERTY) \
    F(B_CAP,              "cap",              1,  1,   "",   "i", BR_LIMITED,     "",            BF_MEMBER | BF_PROPERTY) \
    F(B_INDEX_OF,         "index_of",         2,  2,   "",   "i", BR_INDEXABLE,   "",            BF_MEMBER) \
    F(B_RANGE_INDEX,      "range_index",      2,  3,   "",   "i", BR_INDEXABLE,   "",            BF_MEMBER) \
    F(B_CHECK_LENGTH,     "check_length",     2,  3,   "i",  "i", BR_GROW | BR_GROWSHRINK, "",     BF_MEMBER) \
    F(B_PUSH,             "push",             2,  2,   "e",  "r", BR_GROWABLE,    "push into",   BF_MEMBER | BF_WRITE) \
    F(B_APPEND,           "append",           2,  2,   "a",  "",  BR_GROWABLE,    "append to",   BF_MEMBER | BF_WRITE) \
    F(B_POP,              "pop",              1,  1,   "",   "e", BR_SHRINKABLE,  "",            BF_MEMBER | BF_WRITE | BF_SHRINKS) \
    F(B_POP_N,            "pop_n",            2,  2,   "i",  "",  BR_SHRINKABLE,  "",            BF_MEMBER | BF_WRITE | BF_SHRINKS) \
    F(B_RESIZE,           "resize",           2,  3,   "",   "",  BR_SHRINKABLE,  "resize",      BF_MEMBER | BF_WRITE | BF_SHRINKS) \
    F(B_CLEAR,            "clear",            1,  1,   "",   "",  BR_SHRINKABLE,  "",            BF_MEMBER | BF_WRITE | BF_SHRINKS) \
    F(B_ALLOC_INDEX,      "alloc_index",      2,  2,   "e",  "i", BR_GROW,        "allocate in", BF_MEMBER | BF_WRITE | BF_REUSABLE) \
    F(B_ALLOC_REF,        "alloc_ref",        2,  2,   "e",  "r", BR_GROW,        "allocate in", BF_MEMBER | BF_WRITE | BF_REUSABLE) \
    F(B_FREE,             "free",             2,  2,   "i",  "",  BR_GROW,        "",            BF_MEMBER | BF_WRITE | BF_REUSABLE) \
    F(B_ALLOC_SLICE,      "alloc_slice",      2,  2,   "",   "s", BR_GROW,        "allocate in", BF_MEMBER | BF_WRITE | BF_SLICEPOOL) \
    F(B_REALLOC_SLICE,    "realloc_slice",    3,  3,   "",   "s", BR_GROW,        "allocate in", BF_MEMBER | BF_WRITE | BF_SLICEPOOL) \
    F(B_FREE_SLICE,       "free_slice",       2,  2,   "",   "",  BR_GROW,        "",            BF_MEMBER | BF_WRITE | BF_SLICEPOOL)

enum BuiltinKind {
    #define F(k, n, lo, hi, a, r, rv, gr, fl) k,
    BUILTINS
    #undef F
    B_COUNT
};

struct BuiltinDef {
    BuiltinKind kind;
    const char *name;
    int minargs, maxargs;      // Receiver included for members.
    const char *args;          // Post-receiver argument signature; "" = none/custom.
    const char *rets;          // Return signature; "" = void or custom.
    int recv;                  // BuiltinRecv mask for members.
    const char *grows;         // What a growth by it is called; "" = grows nothing.
    int flags;
};

inline const BuiltinDef builtindefs[] = {
    #define F(k, n, lo, hi, a, r, rv, gr, fl) { k, n, lo, hi, a, r, rv, gr, fl },
    BUILTINS
    #undef F
};

// The first definition of that name. Every call and member access asks.
inline const BuiltinDef *LookupBuiltin(string_view name) {
    static const auto byname = [] {
        unordered_map<string_view, const BuiltinDef *> m;
        for (auto &d : builtindefs) m.emplace(d.name, &d);
        return m;
    }();
    auto it = byname.find(name);
    return it == byname.end() ? nullptr : it->second;
}

// The definition of a kind a checked Call records (Call::builtin).
inline const BuiltinDef &BuiltinByKind(int kind) {
    assert(kind >= 0 && kind < (int)(sizeof(builtindefs) / sizeof(builtindefs[0])) &&
           builtindefs[kind].kind == kind);
    return builtindefs[kind];
}

}  // namespace goose
