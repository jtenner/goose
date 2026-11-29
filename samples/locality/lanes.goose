namespace lanes;

locality("lanes");

const count: u64[4] = [2, 4, 6, 8];
var calls: u64 = 0;
var separated: u64 = 10;

extern fn native_bias(value: u64) -> u64;

fn extract(index: u64) -> u64 {
    calls += 1;
    native_bias(twice(count[index]))
}

locality_member("") fn not_placed() -> u64 { 7 }
