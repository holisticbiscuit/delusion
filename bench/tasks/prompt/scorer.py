"""Item-level F1 for action-item extraction. An item matches when owner (case-insensitive, or both null), due
(exact, or both null) match and at least half of the expected task keywords appear in the task text."""
import json, re


def parse(out):
    m = re.search(r"\[.*\]", out, re.S)
    if not m:
        return None
    try:
        v = json.loads(m.group(0))
    except ValueError:
        return None
    return v if isinstance(v, list) and all(isinstance(x, dict) for x in v) else None


def match(got, want):
    o1, o2 = got.get("owner"), want["owner"]
    if (o1 or None) is None or o2 is None:
        if (o1 or None) is not None or o2 is not None:
            return False
    elif str(o1).strip().lower() != o2.lower():
        return False
    if (got.get("due") or None) != want["due"]:
        return False
    task = str(got.get("task", "")).lower()
    return sum(k in task for k in want["keywords"]) * 2 >= len(want["keywords"])


def score(out, case):
    items, want = parse(out), case["expected"]
    if items is None:
        return 0.0
    if not want:
        return 1.0 if not items else 0.0
    left, hit = list(items), 0
    for w in want:
        for g in left:
            if match(g, w):
                left.remove(g); hit += 1; break
    p = hit / len(items) if items else 0.0
    r = hit / len(want)
    return 0.0 if hit == 0 else 2 * p * r / (p + r)
