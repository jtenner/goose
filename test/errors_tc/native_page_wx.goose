// error: requires a compile-time ReadOnly or ReadWrite permission
fn main() {
    let pages, ok = page_allocate(1);
    assert(ok);
    page_protect(pages, 0, 1, "ReadWriteExecute");
}
