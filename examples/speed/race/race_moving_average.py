"""Race spec for moving_average. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.moving_average}
ROUTES = {"incumbent": "current"}
# add: from cand_moving_average_<route> import moving_average as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_moving_average_lean import moving_average as lean; CANDIDATES["lean"] = lean; ROUTES["lean"] = "remove-work"
from cand_moving_average_arr import moving_average as arr; CANDIDATES["arr"] = arr; ROUTES["arr"] = "C-loop"
from cand_moving_average_sumguard import moving_average as sumguard; CANDIDATES["sumguard"] = sumguard; ROUTES["sumguard"] = "remove-work"
from cand_moving_average_countof import moving_average as countof; CANDIDATES["countof"] = countof; ROUTES["countof"] = "C-loop"
globals().update(common.spec("moving_average", CANDIDATES, ROUTES))
