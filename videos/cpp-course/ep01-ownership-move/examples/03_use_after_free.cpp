#include <cstdio>
int main() {
    int* p = new int(7);
    delete p;
    std::printf("%d\n", *p);       // read a box we gave back
}
