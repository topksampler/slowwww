#include <cstdio>
#include <vector>
struct Slow {
    Slow() {}
    Slow(const Slow&) { std::puts("  copy"); }
    Slow(Slow&&)      { std::puts("  move"); }      // no noexcept
};
struct Fast {
    Fast() {}
    Fast(const Fast&) { std::puts("  copy"); }
    Fast(Fast&&) noexcept { std::puts("  move"); }
};
int main() {
    std::vector<Slow> s; s.reserve(2); s.emplace_back(); s.emplace_back();
    std::puts("Slow: grow from 2 to 4");
    s.emplace_back();
    std::vector<Fast> f; f.reserve(2); f.emplace_back(); f.emplace_back();
    std::puts("Fast: grow from 2 to 4");
    f.emplace_back();
}
