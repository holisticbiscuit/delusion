// Same answer in O(1): a differing-parity pair is one even and one odd number below n.
#include <cstdio>
#include <cstdlib>
int main(int argc, char** argv) {
    unsigned long long n = std::strtoull(argv[1], nullptr, 10);
    std::printf("%llu\n", ((n + 1) / 2) * (n / 2));
}
