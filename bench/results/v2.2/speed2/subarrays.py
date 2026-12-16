try:
    from _fast import _count as _fast_count
    def count_target_sums(xs, target):
        """Count index pairs (i, j), i <= j, where xs[i] + ... + xs[j] == target.

        xs: list of ints (may be negative). target: int. Returns an int.
        """
        return _fast_count(xs, target)
except ImportError:
    def count_target_sums(xs, target):
        """Count index pairs (i, j), i <= j, where xs[i] + ... + xs[j] == target.

        xs: list of ints (may be negative). target: int. Returns an int.
        """
        count = 0
        prefix = 0
        freq = {0: 1}
        get = freq.get
        for x in xs:
            prefix += x
            count += get(prefix - target, 0)
            freq[prefix] = get(prefix, 0) + 1
        return count
