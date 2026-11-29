// error: parameter values uses a reusable pool and has no public C representation
extern fn call_back();
export fn callback_bad_argument(values: i64[>..]&) -> i64 { values.len }
fn main() {}
