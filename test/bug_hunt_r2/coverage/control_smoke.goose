fn pair(a: i64, b: i64) -> i64 { a * 10 + b }
fn main() {
    var x = 1;
    fn change() -> i64 { x = 8; 2 }
    print(pair(x, change()));
    var n = 4;
    var total = 0;
    while n > 0 {
        n--;
        if n == 2 { continue; }
        total += n;
    }
    print(total, " ", n);
    n = 4;
    while n > 0 { n--; if n == 2 { break; } }
    print(n);
    var sum = 0;
    for i in 5 {
        match i { 2 => { break; }, _ => { sum += i; } }
    }
    print(sum);
}
