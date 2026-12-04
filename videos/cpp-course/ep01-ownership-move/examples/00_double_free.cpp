#include <cstdio>
int main() {
    int* p = new int(5);   // ask the heap for 4 bytes
    int* q = p;            // copy the address: two pointers, one box
    delete p;              // give the box back
    delete q;              // give it back again
    std::puts("done");
}
