"""Race spec for count_primes. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.count_primes}
ROUTES = {"incumbent": "current"}
# add: from cand_count_primes_<route> import count_primes as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

# merged into funcs.py: from cand_count_primes_idx import count_primes as idx; CANDIDATES["idx"] = idx; ROUTES["idx"] = "layout"
# merged into funcs.py: from cand_count_primes_idx2 import count_primes as idx2; CANDIDATES["idx2"] = idx2; ROUTES["idx2"] = "layout"
globals().update(common.spec("count_primes", CANDIDATES, ROUTES))
