// warning: no qput sends ::SharedPointer<i64>, so qpoll<::SharedPointer<i64>> receives nothing (§11.2)
fn main() {
    let pointer, ok = qpoll<SharedPointer<i64>>();
    assert(!ok);
    shared_pointer_release(pointer);
}
