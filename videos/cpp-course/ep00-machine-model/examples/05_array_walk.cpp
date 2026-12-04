// An array is boxes side by side. p + 1 moves by sizeof(element), not by 1 byte.
#include <cstdio>
int main() {
    int a[4] = {10, 20, 30, 40};
    int* p = a;
    for (int k = 0; k < 4; ++k)
        std::printf("a[%d] = %d at %p\n", k, *(p + k), (void*)(p + k));
}
