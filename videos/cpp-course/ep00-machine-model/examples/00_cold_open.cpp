// Same-looking code as the Python cold open, opposite answer.
#include <cstdio>
#include <vector>
int main() {
    std::vector<int> a = {1, 2};
    std::vector<int> b = a;     // a new vector: new heap buffer, values copied
    b.push_back(3);
    std::printf("a has %zu elements, b has %zu\n", a.size(), b.size());
    std::printf("a's buffer at %p, b's buffer at %p\n", (void*)a.data(), (void*)b.data());
}
