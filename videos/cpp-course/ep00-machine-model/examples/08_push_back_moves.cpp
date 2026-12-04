// The handle never grows. The heap buffer grows, and moves when it runs out of room.
#include <cstdio>
#include <vector>
int main() {
    std::vector<int> v;
    const int* last = nullptr;
    for (int k = 0; k < 20; ++k) {
        v.push_back(k);
        if (v.data() != last) {
            std::printf("size %2zu  capacity %2zu  buffer at %p  sizeof(v) %zu\n",
                        v.size(), v.capacity(), (void*)v.data(), sizeof v);
            last = v.data();
        }
    }
}
