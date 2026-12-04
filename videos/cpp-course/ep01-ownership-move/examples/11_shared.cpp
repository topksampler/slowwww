#include <cstdio>
#include <memory>
struct Widget { ~Widget() { std::puts("Widget dies"); } };
int main() {
    auto a = std::make_shared<Widget>();
    std::printf("count %ld\n", a.use_count());
    {
        auto b = a;
        std::printf("count %ld\n", a.use_count());
    }
    std::printf("count %ld\n", a.use_count());
    std::printf("sizeof(shared_ptr) = %zu\n", sizeof(a));
    a.reset();
    std::puts("end of main");
}
