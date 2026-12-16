def count_target_sums(xs, target):
    """Count index pairs (i, j), i <= j, where xs[i] + ... + xs[j] == target.

    xs: list of ints (may be negative). target: int. Returns an int.
    """
    count = 0
    n = len(xs)
    for i in range(n):
        s = 0
        for j in range(i, n):
            s += xs[j]
            if s == target:
                count += 1
    return count
