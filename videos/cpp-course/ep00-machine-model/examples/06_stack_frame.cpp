// Locals live in a stack frame that is reused once the function returns.
#include <cstdio>
int& bad() {
    int a = 1;
    return a;       // a reference to a box that is about to be reused
}
int main() {
    int& r = bad();
    std::printf("r = %d (undefined behaviour: anything can happen)\n", r);
}
