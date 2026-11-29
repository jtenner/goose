namespace signal_native;

extern fn record_entry() = "signal_test_record_entry";
extern fn run(mode: i64, address: u64, input: i64) -> i64 = "signal_test_run";
