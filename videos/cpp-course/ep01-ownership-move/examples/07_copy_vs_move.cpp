#include <cstdio>
#include <vector>
#include <utility>
int main() {
    std::vector<int> a(1000000, 1);
    std::printf("a buffer %p\n", (void*)a.data());
    std::vector<int> c = a;                  // copy: a new buffer, a million ints copied
    std::printf("c buffer %p (copy)\n", (void*)c.data());
    std::vector<int> m = std::move(a);       // move: steal a's buffer, copy three pointers
    std::printf("m buffer %p (move)\n", (void*)m.data());
    std::printf("a.size() = %zu after the move\n", a.size());
}
