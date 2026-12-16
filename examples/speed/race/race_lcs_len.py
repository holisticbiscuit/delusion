"""Race spec for lcs_len. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.lcs_len}
ROUTES = {"incumbent": "current"}
# add: from cand_lcs_len_<route> import lcs_len as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_lcs_len_tr import lcs_len as tr; CANDIDATES["tr"] = tr; ROUTES["tr"] = "remove-work"
from cand_lcs_len_np import lcs_len as np; CANDIDATES["np"] = np; ROUTES["np"] = "C-loop"
from cand_lcs_len_loop import lcs_len as loop; CANDIDATES["loop"] = loop; ROUTES["loop"] = "tuning"

globals().update(common.spec("lcs_len", CANDIDATES, ROUTES))
