// The inference check must leave each argument's assignment to its final check.
fn main() {
    var literals = [];
    let a: i64;
    let b: i64;
    literals.append([(block { a = 5; 6 }), (block { b = a + 2; b })]);
    print(literals, " ", a, " ", b);

    // The final check must retain narrowing and assignment for later code.
    var n = 8;
    var option: i64? = n;
    var narrowed = [];
    let c: i64;
    narrowed.push((block { option .= null; c = 9; c }));
    if !option { print(narrowed, " ", c); }

    // Typed receivers follow the same source order without inference.
    var typed: i64[>..] = [];
    let d: i64;
    typed.append([(block { d = 10; d }), d + 1]);
    print(typed, " ", d);
}
