#include <cstdio>
int main() { int x = 5; int& r = x; r = r + 1; std::printf("x = %d\n", x); }
