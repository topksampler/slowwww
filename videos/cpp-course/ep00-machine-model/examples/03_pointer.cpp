// A pointer is a box that holds an address (just a number).
#include <cstdio>
int main() {
    int x = 5;
    int* p = &x;    // p holds x's address
    std::printf("x lives at   %p\n", (void*)&x);
    std::printf("p holds      %p\n", (void*)p);
    std::printf("p itself is  %zu bytes, at %p\n", sizeof p, (void*)&p);
    *p = 9;         // go to that address, write an int
    std::printf("x is now %d\n", x);           // 9
}
