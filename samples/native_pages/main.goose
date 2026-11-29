import memory;

fn main() {
    let page_bytes = page_size();
    let pages, ok = page_reserve(2);
    assert(ok && shared_size(pages) == 2 * page_bytes);
    defer assert(shared_close(pages));

    assert(page_commit(pages, 0, 1, "ReadWrite"));
    assert(memory::with_write_view<u64>(pages, 0, 128) { values =>
        values[0] = 42;
        values[1] = 100;
    });
    assert(page_protect(pages, 0, 1, "ReadOnly"));
    assert(memory::with_read_view<u64>(pages, 0, 128) { values =>
        print(values[0] + values[1]);
    });
    assert(page_decommit(pages, 0, 1));
}
