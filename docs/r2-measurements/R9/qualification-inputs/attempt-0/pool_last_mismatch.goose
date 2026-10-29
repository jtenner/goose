var pool: i64[>..] = [7, 7];
struct Links { a: i64&<u32 in pool>?, b: i64&<u32 in pool>?, c: i64&<u32 in pool>?, d: i64&<u32 in pool>? }
struct Node { value: i64, next: Node&<u32>? }
fn eq_links(a: Links&, b: Links&) -> bool { a == b }
fn eq_node(a: Node&, b: Node&) -> bool { a == b }

fn main() { let a = Links { pool[0], pool[0], pool[0], pool[0] }; let b = Links { pool[0], pool[0], pool[0], pool[1] }; var hits: i64 = 0; for i in 0..10485760 { if !eq_links(a,b) { hits++; } } print(hits == 10485760); }
