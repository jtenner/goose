// Relative-reference members compare by target identity (spec section 4.5).
struct Node { value: i64, next: Node&<u32>? }
fn main() {
    var nodes: Node[>..] = [];
    nodes.push(Node { value: 1, next: null });
    nodes.push(Node { value: 2, next: nodes[0] });
    nodes.push(Node { value: 2, next: nodes[0] });
    nodes.push(Node { value: 2, next: nodes[2] });
    nodes.push(Node { value: 2, next: null });
    nodes.push(Node { value: 2, next: null });
    print("same_target ", nodes[1].next .== nodes[2].next);
    print("same_records ", nodes[1] == nodes[2]);
    print("different_target ", nodes[1].next .== nodes[3].next);
    print("different_records ", nodes[1] == nodes[3]);
    print("same_null ", nodes[4] == nodes[5]);
    print("self ", nodes[1] == nodes[1]);
}
