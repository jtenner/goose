namespace memory;

// The pin is private to this activation. The slice borrows its storage
// lifetime, and defer releases it even on a return through the callback.
fn with_write_view<T, F>(owner: SharedOwner, byte_offset: u64, count: u64) -> bool {
    let pin, ok = page_borrow<T>(owner, byte_offset, count, "ReadWrite");
    if !ok { return false; }
    defer shared_release(pin);
    F(unsafe_page_slice<T>(pin, "ReadWrite"));
    true
}

fn with_read_view<T, F>(owner: SharedOwner, byte_offset: u64, count: u64) -> bool {
    let pin, ok = page_borrow<T>(owner, byte_offset, count, "ReadOnly");
    if !ok { return false; }
    defer shared_release(pin);
    F(unsafe_page_slice<T>(pin, "ReadOnly"));
    true
}
