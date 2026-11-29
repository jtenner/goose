// error: cannot assign
import memory;
fn main() {
    let pages, ok = page_allocate(1);
    assert(ok);
    memory::with_read_view<u64>(pages, 0, 1) { values => values[0] = 42; };
}
