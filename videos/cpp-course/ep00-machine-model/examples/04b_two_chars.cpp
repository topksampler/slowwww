#include <cstdio>
struct U { char a; char b; int i; };
int main() { std::printf("U: %zu bytes\n", sizeof(U)); int a[4]; std::printf("sizeof a = %zu\n", sizeof a); }
