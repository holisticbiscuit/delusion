def count_inversions(xs):
    n = len(xs)
    c = 0
    for i in range(n):
        for j in range(i + 1, n):
            if xs[i] > xs[j]:
                c += 1
    return c


def divisor_sum_total(n):
    total = 0
    for k in range(1, n + 1):
        for d in range(1, k + 1):
            if k % d == 0:
                total += d
    return total


def window_distinct(xs, k):
    return [len(set(xs[i:i + k])) for i in range(len(xs) - k + 1)]
