import .lanes;
import .arithmetic;

locality_config("lanes", 64, 4096, 16384);
locality_place("lanes", "lanes::extract", 0, 8, 16, -1);
locality_place("lanes", "lanes::count", 0, 16, -1, 4096);
locality_place("lanes", "lanes::calls", 0, 8, -1, 8192);
locality_place("lanes", "lanes::separated", 1, 8, -1, 8272);
locality_slot("lanes", 128, 32);
locality_import("lanes", "native_bias");
locality_import("lanes", "gs_idxfail");

extern fn invoke_lane(address: u64, value: u64) -> u64;

fn main() {
    assert(lanes::not_placed() == 7);
    assert(lanes::extract(2) == 15);
    assert(lanes::calls == 1 && lanes::separated == 10);
    let layout = locality_manifest("lanes");
    assert(layout.len != 0);
    let image, mapped = locality_load("lanes");
    if mapped {
        let entry, ok = locality_entry(image, "lanes::extract");
        assert(ok && !shared_close(image));
        assert(invoke_lane(unsafe_page_address(entry, 0), 2) == 15);
        shared_release(entry);
        assert(shared_close(image));
        assert(lanes::calls == 1);
    } else {
        assert(unsafe_locality_base("lanes") % page_size() == 0);
    }
    print("lane locality ok");
}
