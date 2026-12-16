"""Race spec for anagram_groups. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.anagram_groups}
ROUTES = {"incumbent": "current"}
# add: from cand_anagram_groups_<route> import anagram_groups as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_anagram_groups_np import anagram_groups as np; CANDIDATES["np"] = np; ROUTES["np"] = "layout"
from cand_anagram_groups_join import anagram_groups as join; CANDIDATES["join"] = join; ROUTES["join"] = "tuning"

globals().update(common.spec("anagram_groups", CANDIDATES, ROUTES))
