// Every variable is a box of bytes at an address.
#include <cstdio>
int main() {
    char   c = 'A';
    int    i = 42;
    double d = 3.5;
    std::printf("char   c: %zu byte  at %p\n", sizeof c, (void*)&c);
    std::printf("int    i: %zu bytes at %p\n", sizeof i, (void*)&i);
    std::printf("double d: %zu bytes at %p\n", sizeof d, (void*)&d);
}
