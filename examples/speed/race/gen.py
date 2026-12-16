"""Random input generators for race.py (GEN): small inputs the original can finish, mixed types on purpose."""
S = type("S", (str,), {})  # a str subclass


def _items(r, n=30):
    pool = r.choice([[0, 1, 2, 3], [1, 1.0, True, 0, False], ["a", "b", "ab"], [2**70, 1, -1], [(1,), (2,), (1,)]])
    return [r.choice(pool) for _ in range(r.randint(0, n))]


def _word(r, al, n=14):
    return "".join(r.choice(al) for _ in range(r.randint(0, n)))


_AL = ["ab", "abc", "abcdefghijklmn", "aé€", "ab \n\t", "ACGT"]
GEN = {
 "dedupe": lambda r: (r.choice([list, tuple])(_items(r)),),
 "fib": lambda r: (r.choice([r.randint(-3, 22), float(r.randint(0, 15)), r.random() * 10, r.random() < .5]),),
 "count_primes": lambda r: (r.randint(-5, 3000),),
 "word_freq": lambda r: (" ".join(_word(r, r.choice(_AL), 4) for _ in range(r.randint(0, 40))),),
 "two_sum": lambda r: (_items(r, 14) if r.random() < .3 else [r.randint(-9, 9) for _ in range(r.randint(0, 40))],
                       r.choice([r.randint(-9, 9), 2, 2.0, 4.5])),
 "matmul": lambda r: (lambda n, m, p, v: ([[v() for _ in range(m)] for _ in range(n)], [[v() for _ in range(p)] for _ in range(m)]))(
     r.randint(1, 6), r.randint(1, 6), r.randint(1, 6), r.choice([lambda: r.randint(-9, 9), lambda: r.random(), lambda: r.choice([2**70, True, 3])])),
 "lcs_len": lambda r: (lambda al: (_word(r, al, 40), _word(r, al, 40)))(r.choice(_AL)) if r.random() < .8
     else ([r.randint(0, 3) for _ in range(r.randint(0, 20))], [r.randint(0, 3) for _ in range(r.randint(0, 20))]),
 "anagram_groups": lambda r: (lambda al: ([(S if r.random() < .2 else str)(_word(r, al, 20)) for _ in range(r.randint(0, 120))],))(r.choice(_AL)),
 "moving_average": lambda r: (lambda xs: (xs, r.randint(1, len(xs) + 1)))(
     r.choice([[r.random() for _ in range(r.randint(1, 60))], [r.randint(-9, 9) for _ in range(r.randint(1, 60))]])),
 "flatten": lambda r: (_nest(r, 3),),
}


def _nest(r, d):
    return [_nest(r, d - 1) if d and r.random() < .5 else r.choice([1, "a", (2,), None]) for _ in range(r.randint(0, 4))]
