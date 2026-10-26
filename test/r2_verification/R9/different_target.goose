// Equal relative offsets can refer to different targets.
struct Node { value: i64, next: Node&<u32>? }
fn main() {
    var nodes: Node[>..] = [];
    nodes.push(Node { value: 1, next: null });
    nodes.push(Node { value: 2, next: nodes[0] });
    nodes.push(Node { value: 2, next: nodes[1] });
    print("different_target ", nodes[1].next .== nodes[2].next);
    print("different_records ", nodes[1] == nodes[2]);
}
