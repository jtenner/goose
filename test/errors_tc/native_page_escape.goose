// error: does not outlive the destination
import memory;
fn main() {
    let pages, ok = page_allocate(1);
    assert(ok);
    var storage: u64[1] = [0];
    var escaped = storage[..];
    memory::with_write_view<u64>(pages, 0, 1) { values => escaped = values; };
    print(escaped.len);
}
