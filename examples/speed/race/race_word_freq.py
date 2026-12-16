"""Race spec for word_freq. Add candidates below; do not change common.py."""
import common, funcs

CANDIDATES = {"incumbent": funcs.word_freq}
ROUTES = {"incumbent": "current"}
# add: from cand_word_freq_<route> import word_freq as <name>; CANDIDATES["<name>"] = <name>; ROUTES["<name>"] = "<route kind>"

from cand_word_freq_count import word_freq as count; CANDIDATES["count"] = count; ROUTES["count"] = "C-loop"
from cand_word_freq_chunk import word_freq as chunk; CANDIDATES["chunk"] = chunk; ROUTES["chunk"] = "layout"
from cand_word_freq_bytes import word_freq as bytes; CANDIDATES["bytes"] = bytes; ROUTES["bytes"] = "data-layout"

globals().update(common.spec("word_freq", CANDIDATES, ROUTES))
