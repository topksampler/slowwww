#include <cstdio>
struct Widget {
    int id;
    Widget(int i) : id(i) { std::printf("Widget %d born\n", id); }
    ~Widget()             { std::printf("Widget %d dies\n", id); }
};
int main() {
    Widget a(1);
    {
        Widget b(2);
        Widget c(3);
        std::puts("end of inner block");
    }
    std::puts("end of main");
}
