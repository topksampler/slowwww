#include <cstdio>
#include <string>
struct Buffer {
    std::string data;          // the member owns its bytes; nothing to write
};
int main() {
    Buffer a{"hello"};
    Buffer b = a;
    std::printf("a.data %p\nb.data %p\n", (void*)a.data.data(), (void*)b.data.data());
    std::puts("clean exit");
}
