#include <cstdio>
int* make() { return new int(42); }
int main() {
    int* a = make();
    std::printf("got %d\n", *a);
    a = make();                    // the first box is now unreachable
    std::printf("got %d\n", *a);
    delete a;
}
