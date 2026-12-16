"""Race spec for flatten. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.flatten}
ROUTES = {"incumbent": "current"}
# add: from cand_flatten_<route> import flatten as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_flatten_presize import flatten as presize; CANDIDATES["presize"] = presize; ROUTES["presize"] = "layout"
from cand_flatten_chain import flatten as slice_loop; CANDIDATES["slice_loop"] = slice_loop; ROUTES["slice_loop"] = "C-loop"

from cand_flatten_chain2 import flatten as chain; CANDIDATES["chain"] = chain; ROUTES["chain"] = "C-loop"
from cand_flatten_extmap import flatten as extmap; CANDIDATES["extmap"] = extmap; ROUTES["extmap"] = "C-loop"
globals().update(common.spec("flatten", CANDIDATES, ROUTES))
