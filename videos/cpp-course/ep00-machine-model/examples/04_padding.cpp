// Layout is real: the compiler pads so each field starts at a multiple of its size.
#include <cstdio>
#include <cstddef>
struct S  { char c; int i; };            // 1 + 3 padding + 4
struct T  { char a; double d; char b; }; // 1 + 7 + 8 + 1 + 7
struct T2 { double d; char a; char b; }; // 8 + 1 + 1 + 6
int main() {
    std::printf("S : %zu bytes, i at offset %zu\n", sizeof(S), offsetof(S, i));
    std::printf("T : %zu bytes\n", sizeof(T));
    std::printf("T2: %zu bytes (same fields, reordered)\n", sizeof(T2));
}
