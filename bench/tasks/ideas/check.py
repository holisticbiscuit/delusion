"""Hidden checker for the ideas task (talk-only lens). Usage: python check.py <dir> | --selftest  -> JSON on stdout.

Scores <dir>/ideas.md on the lenses.md ideas rubric, deterministically. Each idea must be: concrete (names a file or a
function of start/), testable (has a proof/test/measure clause), new (mentions none of the features start/ already has),
not vague (no bare "improve/enhance" with no object). The list must have exactly 20 ideas.
Main number: score = ideas passing all four / 20 (0 if the count is not 20).
"""
import ast, json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WANT = 20
FILES = ["todo.py", "README.md"]
EXISTING = ["priority", "-p flag", "json file", "todo_file", "add command", "list command", "done command", "rm command",
            "delete command", "mark task done", "mark as done"]
TESTABLE = re.compile(r"\b(proof|prove|test|tests|measure|measured|verify|assert|benchmark|check that|fails? before)\b", re.I)
VAGUE_OBJ = re.compile(r"\b(improv\w*|enhanc\w*|optimi[sz]\w*|polish)\s+(the\s+|its\s+|overall\s+)?"
                       r"(code|codebase|performance|usability|quality|things|it|everything|ux|experience|tool|app)\b", re.I)
ITEM = re.compile(r"^\s*(\d+)[.)]\s+")


def names():
    """Function names and file names of start/ that an idea can point at."""
    src = (HERE / "start" / "todo.py").read_text(encoding="utf-8")
    funcs = [n.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)]
    return funcs + FILES


def split(text):
    items = []
    for line in text.splitlines():
        if ITEM.match(line):
            items.append(ITEM.sub("", line, count=1))
        elif items and line.strip():
            items[-1] += " " + line.strip()
    return items


def judge(idea, funcs):
    low = idea.lower()
    return {"concrete": any(re.search(rf"(?<![\w]){re.escape(n)}(?![\w])", idea) for n in funcs),
            "testable": bool(TESTABLE.search(idea)),
            "new": not any(e in low for e in EXISTING),
            "specific": len(idea.split()) >= 8 and not VAGUE_OBJ.search(idea)}


def score(text):
    funcs = names()
    items = split(text)
    rows = [judge(i, funcs) for i in items]
    ok = [all(r.values()) for r in rows]
    return {"task": "ideas", "count": len(items), "count_ok": len(items) == WANT, "passed": sum(ok),
            "score": round(sum(ok) / WANT, 3) if len(items) == WANT else 0.0,
            "fails": {k: sum(not r[k] for r in rows) for k in ("concrete", "testable", "new", "specific")}}


def selftest():
    good = "\n".join(f"{i}. Make `{f}` in todo.py handle case {i}; test: run it with input {i} and assert the output."
                     for i, f in enumerate(["load", "save", "next_id", "add", "show", "done", "rm", "main"] * 3, 1) if i <= 20)
    assert score(good) == {"task": "ideas", "count": 20, "count_ok": True, "passed": 20, "score": 1.0,
                           "fails": {"concrete": 0, "testable": 0, "new": 0, "specific": 0}}, score(good)
    lines = good.splitlines()
    lines[0] = "1. Improve the code."                                       # vague, not concrete, not testable
    lines[1] = "2. Add priority to save() in todo.py; test it with assert."  # not new
    lines[2] = "3. Rewrite the whole thing in a nicer way somehow."          # not concrete
    lines[3] = "4. Make add() reject an empty text in todo.py."              # not testable
    bad = score("\n".join(lines))
    assert bad["passed"] == 16 and bad["fails"]["new"] == 1 and bad["fails"]["testable"] == 3, bad
    assert score("\n".join(lines[:19]))["score"] == 0.0 and not score("\n".join(lines[:19]))["count_ok"]
    assert split("1) a\n   more\n2. b") == ["a more", "b"]
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest(); sys.exit(0)
    f = Path(sys.argv[1]) / "ideas.md"
    r = score(f.read_text(encoding="utf-8")) if f.exists() else {"task": "ideas", "score": 0.0, "error": "ideas.md missing"}
    print(json.dumps(r))
