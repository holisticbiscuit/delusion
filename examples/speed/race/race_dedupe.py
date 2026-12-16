"""Race spec for dedupe. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.dedupe}
ROUTES = {"incumbent": "current"}
# add: from cand_dedupe_<route> import dedupe as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_dedupe_scatter import dedupe as scatter; CANDIDATES["scatter"] = scatter; ROUTES["scatter"] = "layout"
from cand_dedupe_sorted import dedupe as sorted; CANDIDATES["sorted"] = sorted; ROUTES["sorted"] = "remove-work"

globals().update(common.spec("dedupe", CANDIDATES, ROUTES))
