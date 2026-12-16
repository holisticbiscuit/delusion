"""Race spec for two_sum. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.two_sum}
ROUTES = {"incumbent": "current"}
# add: from cand_two_sum_<route> import two_sum as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_two_sum_array import two_sum as array; CANDIDATES["array"] = array; ROUTES["array"] = "C-loop"
from cand_two_sum_arrayloose import two_sum as arrayloose; CANDIDATES["arrayloose"] = arrayloose; ROUTES["arrayloose"] = "C-loop"
from cand_two_sum_bloom import two_sum as bloom; CANDIDATES["bloom"] = bloom; ROUTES["bloom"] = "layout"

globals().update(common.spec("two_sum", CANDIDATES, ROUTES))
