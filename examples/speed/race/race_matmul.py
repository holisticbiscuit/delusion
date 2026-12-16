"""Race spec for matmul. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.matmul}
ROUTES = {"incumbent": "current"}
# add: from cand_matmul_<route> import matmul as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_matmul_arr import matmul as arr; CANDIDATES["arr"] = arr; ROUTES["arr"] = "layout"
from cand_matmul_fused import matmul as fused; CANDIDATES["fused"] = fused; ROUTES["fused"] = "remove-work"
from cand_matmul_nested import matmul as nested; CANDIDATES["nested"] = nested; ROUTES["nested"] = "C-loop"

globals().update(common.spec("matmul", CANDIDATES, ROUTES))
