#include <cstdio>
#include <vector>
std::vector<int> make() {
    std::vector<int> v(1000000, 7);
    std::printf("inside make: %p\n", (void*)v.data());
    return v;                     // no copy: the buffer just changes owner
}
int main() {
    std::vector<int> w = make();
    std::printf("in main:     %p\n", (void*)w.data());
}
