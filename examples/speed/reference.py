"""The ten original, deliberately slow functions. Correctness reference for funcs.py."""


def dedupe(items):
    out = []
    for x in items:
        if x not in out:
            out.append(x)
    return out


def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


def count_primes(n):
    count = 0
    for k in range(2, n):
        is_p = True
        for d in range(2, k):
            if k % d == 0:
                is_p = False
                break
        if is_p:
            count += 1
    return count


def word_freq(text):
    words = text.split()
    return {w: words.count(w) for w in words}


def two_sum(nums, target):
    for i in range(len(nums)):
        for j in range(i + 1, len(nums)):
            if nums[i] + nums[j] == target:
                return (i, j)
    return None


def matmul(a, b):
    n, m, p = len(a), len(b), len(b[0])
    out = [[0] * p for _ in range(n)]
    for i in range(n):
        for j in range(p):
            for k in range(m):
                out[i][j] += a[i][k] * b[k][j]
    return out


def lcs_len(a, b):
    prev = [0] * (len(b) + 1)
    for ca in a:
        cur = [0]
        for j, cb in enumerate(b):
            cur = cur + [prev[j] + 1 if ca == cb else max(prev[j + 1], cur[j])]
        prev = cur
    return prev[-1]


def anagram_groups(words):
    groups = []
    for w in words:
        for g in groups:
            if sorted(g[0]) == sorted(w):
                g.append(w)
                break
        else:
            groups.append([w])
    return groups


def moving_average(xs, k):
    return [sum(xs[i:i + k]) / k for i in range(len(xs) - k + 1)]


def flatten(nested):
    out = []
    for x in nested:
        out = out + (flatten(x) if isinstance(x, list) else [x])
    return out
