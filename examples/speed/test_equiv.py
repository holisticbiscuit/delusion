"""Edge-case equivalence with reference.py (pins original behaviour)."""
import random
import funcs as F, reference as R

rng = random.Random(7)
eq = lambda name, *a: (getattr(F, name)(*a) == getattr(R, name)(*a)) or (_ for _ in ()).throw(AssertionError((name, a)))

for items in ([], [1], [3, 1, 3, 2, 1], [[1], [1], [2]], [1, True, 1.0, 0, False], "abca"):
    eq("dedupe", items)
for n in [*range(-5, 25), True, False, 2.0, 7.0, 10.5, -1.5]:
    eq("fib", n)
    assert type(F.fib(n)) is type(R.fib(n)), n  # floats stay floats, ints stay ints
for n in (0, 1, 2, 3, 4, 10, 97, 100, 1000):
    eq("count_primes", n)
for t in ("", "a", "a b a  c\nb a"):
    eq("word_freq", t)
for _ in range(300):
    nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 12))]
    eq("two_sum", nums, rng.randint(-6, 6))
for a, b in (([[1, 2], [3, 4]], [[5], [6]]), ([[1.5, 2.25]], [[0.1], [0.2]]), ([[10**30, 1]], [[10**30], [2]])):
    eq("matmul", a, b)
for _ in range(300):
    a = "".join(rng.choice("ab c") for _ in range(rng.randint(0, 15)))
    b = "".join(rng.choice("abd") for _ in range(rng.randint(0, 15)))
    eq("lcs_len", a, b)
for ws in ([], ["ab", "ba", "c", "abc", "cab", "c"],):
    eq("anagram_groups", ws)
for ws in ([rng.choice(["ab", "ba", "abc", "cab", "", "z"]) for _ in range(40)],  # numpy path: 32+ ASCII words
           [rng.choice(["abcdefghijkl", "lkjihgfedcba", "ab", "ba"]) for _ in range(40)],  # words over 10 letters
           [rng.choice(["é", "e", "ab", "ba"]) for _ in range(40)]):  # non-ASCII: general path
    eq("anagram_groups", ws)
for xs, k in (([1, 2, 3, 4], 2), ([1, 2], 3), ([5], 1), ([1.0, 2.0, 3.0], 3)):
    eq("moving_average", xs, k)
for nested in ([], [1, [2, [3, [4]], 5]], [[], [[]], 7]):
    eq("flatten", nested)
def sieve_count(n):  # plain sieve, trusted reference for n too big for the original
    s = bytearray([1]) * max(n, 2); s[0] = s[1] = 0
    for p in range(2, int(n ** 0.5) + 1):
        if s[p]:
            s[p * p::p] = bytes(len(range(p * p, n, p)))
    return s[:n].count(1)
for n in (*range(400, 3000, 7), 2 ** 20 - 1, 2 ** 20, 2 ** 20 + 1, 2 ** 20 + 7, 2 * 10 ** 6):  # table edge and sieve fallback
    assert F.count_primes(n) == sieve_count(n), n
a, b = 0, 1
for n in range(2000):  # table range and fast-doubling range against a plain loop
    assert F.fib(n) == a, n
    a, b = b, a + b
print("ok")
