// Alias qualifiers restrict contents; var bindings can still replace whole values.
type Frozen = Middle;
type Middle = const Last;
type Last = Item;
type Mutable = MutableMiddle;
type MutableMiddle = MutableLast;
type MutableLast = Item;
type Scalar = ScalarMiddle;
type ScalarMiddle = const ScalarLast;
type ScalarLast = i64;
struct Item { x: i64 }
fn main() {
    var frozen: Frozen = Item { x: 1 };
    print(frozen.x);
    frozen = Item { x: 2 };
    print(frozen.x);
    var mutable: Mutable = Item { x: 3 };
    mutable.x = 4;
    print(mutable.x);
    var scalar: Scalar = 5;
    scalar = 6;
    print(scalar);
}
