#include <cstdio>
#include <cstring>
struct Buffer {
    char* data;
    Buffer(const char* s) { data = new char[std::strlen(s) + 1]; std::strcpy(data, s); }
    ~Buffer() { delete[] data; }
    // no copy constructor written: the compiler copies the pointer
};
int main() {
    std::setvbuf(stdout, nullptr, _IONBF, 0);   // print now, before the crash
    Buffer a("hello");
    Buffer b = a;              // b.data == a.data
    std::printf("a.data %p\nb.data %p\n", (void*)a.data, (void*)b.data);
}                              // both destructors delete the same bytes
