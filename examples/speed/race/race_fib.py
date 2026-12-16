"""Race spec for fib. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.fib}
ROUTES = {"incumbent": "current"}
# add: from cand_fib_<route> import fib as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_fib_guard import fib as guard; CANDIDATES["guard"] = guard; ROUTES["guard"] = "tuning"
from cand_fib_type import fib as typecall; CANDIDATES["typecall"] = typecall; ROUTES["typecall"] = "tuning"
from cand_fib_classfirst import fib as classfirst; CANDIDATES["classfirst"] = classfirst; ROUTES["classfirst"] = "tuning"
from cand_fib_dictclass import fib as dictclass; CANDIDATES["dictclass"] = dictclass; ROUTES["dictclass"] = "layout"
from cand_fib_classdict import fib as classdict; CANDIDATES["classdict"] = classdict; ROUTES["classdict"] = "layout"
globals().update(common.spec("fib", CANDIDATES, ROUTES))
