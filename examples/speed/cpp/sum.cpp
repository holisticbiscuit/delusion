// Naive: counts pairs j < i < n whose parities differ, by looping over every pair. O(n^2).
#include <cstdio>
#include <cstdlib>
int main(int argc, char** argv) {
    unsigned long long n = std::strtoull(argv[1], nullptr, 10), s = 0;
    for (unsigned long long i = 0; i < n; i++)
        for (unsigned long long j = 0; j < i; j++) s += (i ^ j) & 1;
    std::printf("%llu\n", s);
}
