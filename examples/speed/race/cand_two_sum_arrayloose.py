"""two_sum: as cand_two_sum_array but no per-element type guard (array('q') accepts anything with __index__)."""
import cand_two_sum_array as _m
import sys

def two_sum(nums, target):
    _m.STRICT = False
    return _m.two_sum(nums, target)
