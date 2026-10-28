// Pool allocation uses the same pending element inference as push.
fn main() {
    reusable var out = [];
    let x: i64;
    let i = out.alloc_index((block { x = 2; 1 }));
    print(i, " ", out, x);
}
