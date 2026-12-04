#include <memory>
int main() {
    std::unique_ptr<int> p = std::make_unique<int>(5);
    std::unique_ptr<int> q = p;   // try to copy the owner
}
