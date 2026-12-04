// A vector is a small handle on the stack; its elements live on the heap.
#include <cstdio>
#include <vector>
int main() {
    int local = 0;
    std::vector<int> v(1000);
    std::printf("sizeof(v)      = %zu bytes (pointer, size, capacity)\n", sizeof v);
    std::printf("v (handle) at    %p   <- near the local: stack\n", (void*)&v);
    std::printf("local      at    %p\n", (void*)&local);
    std::printf("v.data()   at    %p   <- far away: heap\n", (void*)v.data());
}
