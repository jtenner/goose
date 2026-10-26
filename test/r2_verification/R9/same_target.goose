// Equal records that refer to the same target must compare equal.
struct Node { value: i64, next: Node&<u32>? }
fn main() {
    var nodes: Node[>..] = [];
    nodes.push(Node { value: 1, next: null });
    nodes.push(Node { value: 2, next: nodes[0] });
    nodes.push(Node { value: 2, next: nodes[0] });
    print("same_target ", nodes[1].next .== nodes[2].next);
    print("same_records ", nodes[1] == nodes[2]);
}
