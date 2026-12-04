#include <cstdio>
#include <string>
#include <utility>
int main() {
    std::string a(100, 'x');                 // 100 chars on the heap
    std::printf("a.data() = %p, size %zu\n", (void*)a.data(), a.size());
    std::string&& r = std::move(a);          // std::move alone: nothing happens
    std::printf("after std::move: a.size() = %zu\n", a.size());
    std::string b = std::move(a);            // the move constructor does the work
    std::printf("b.data() = %p, size %zu\n", (void*)b.data(), b.size());
    std::printf("a.size() = %zu\n", a.size());
    (void)r;
}
