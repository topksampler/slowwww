// C++ copies by default. A reference is a second name for the same box.
#include <cstdio>
int main() {
    int x = 5;
    int y = x;      // a new box, the value 5 copied in
    y = 7;
    std::printf("copy:      x=%d y=%d\n", x, y);   // x=5 y=7

    int& r = x;     // no new box: r IS x
    r = 7;
    std::printf("reference: x=%d r=%d  same address? %s\n",
                x, r, (&r == &x) ? "yes" : "no"); // x=7, yes
}
