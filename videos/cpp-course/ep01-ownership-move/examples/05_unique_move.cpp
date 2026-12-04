#include <cstdio>
#include <memory>
#include <utility>
int main() {
    auto p = std::make_unique<int>(5);
    std::printf("p holds %p, value %d\n", (void*)p.get(), *p);
    auto q = std::move(p);
    std::printf("q holds %p, value %d\n", (void*)q.get(), *q);
    std::printf("p is %s\n", p ? "not null" : "null");
    std::printf("sizeof(unique_ptr<int>) = %zu, sizeof(int*) = %zu\n", sizeof(q), sizeof(int*));
}
