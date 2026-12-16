"""Writing lens checker: a fresh reader answers questions from the document alone; a second model lists false claims.

  python reader_quiz.py README.md questions.json [--source src.py ...] [--runs 3] [--reader haiku] [--checker sonnet]
  python reader_quiz.py --selftest

questions.json: [{"q": "What exit code means a missing column?", "a": "\\b3\\b"}, ...]  ("a" is a regex, case-insensitive)
Write the questions from what a reader must be able to do, before you edit the document, and never change them after.
Prints JSON: quiz (share right over all runs), per-question hits, false_claims (mean count, needs --source), words.
--runner replaces the model call (a command that reads the prompt on stdin), e.g. for another host's CLI.
"""
import json, re, shlex, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BARE = "--tools '' --system-prompt '' --strict-mcp-config --setting-sources '' --no-session-persistence"


def ask(runner, text):
    try:
        return subprocess.run(shlex.split(runner), input=text, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=300).stdout
    except subprocess.TimeoutExpired:
        return ""


def obj(out):
    m = re.search(r"\{.*\}", out, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except ValueError:
        return {}


def quiz(doc, qs, runner, runs=3):
    listing = "\n".join(f"{i + 1}. {q['q']}" for i, q in enumerate(qs))
    p = (f"Here is a document. You have nothing else: answer only from it. If it does not say, answer \"not stated\"."
         f"\n\n<document>\n{doc}\n</document>\n\nQuestions:\n{listing}\n\n"
         f"Reply with only a JSON object mapping the question number (as a string) to your short answer.")
    with ThreadPoolExecutor(runs) as ex:
        answers = list(ex.map(lambda _: obj(ask(runner, p)), range(runs)))
    hits = [sum(bool(re.search(q["a"], str(a.get(str(i + 1), "")), re.I)) for a in answers) for i, q in enumerate(qs)]
    return sum(hits) / (len(qs) * runs), hits, answers


def false_claims(doc, sources, runner, runs=2):
    src = "\n\n".join(f"<file name=\"{n}\">\n{t}\n</file>" for n, t in sources)
    p = (f"Compare this document with the source files it describes. List every statement in the document that is "
         f"false or not supported by the sources. Ignore style.\n\n<document>\n{doc}\n</document>\n\n{src}\n\n"
         f'Reply with only JSON: {{"false_claims": ["..."]}}')
    with ThreadPoolExecutor(runs) as ex:
        found = list(ex.map(lambda _: obj(ask(runner, p)).get("false_claims", []), range(runs)))
    return sum(len(f) for f in found) / runs, found


def selftest():
    py = shlex.quote(sys.executable)
    fake = f"{py} -c \"import sys; t=sys.stdin.read(); print('{{\\\"1\\\": \\\"3\\\", \\\"2\\\": \\\"not stated\\\"}}')\""
    score, hits, _ = quiz("exit code 3", [{"q": "code?", "a": r"\b3\b"}, {"q": "flag?", "a": "--json"}], fake, runs=2)
    assert score == 0.5 and hits == [2, 0], (score, hits)
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest(); sys.exit(0)
    if len(a) < 2:
        print(__doc__); sys.exit(2)
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    srcs = [a[i + 1] for i, x in enumerate(a) if x == "--source"]
    reader = opt("--runner") or f"claude -p --model {opt('--reader', 'haiku')} {BARE}"
    checker = opt("--runner") or f"claude -p --model {opt('--checker', 'sonnet')} {BARE}"
    doc = Path(a[0]).read_text(encoding="utf-8")
    qs = json.loads(Path(a[1]).read_text(encoding="utf-8"))
    score, hits, _ = quiz(doc, qs, reader, int(opt("--runs", 3)))
    out = {"quiz": score, "hits": hits, "words": len(doc.split())}
    if srcs:
        out["false_claims"], out["claims"] = false_claims(doc, [(s, Path(s).read_text(encoding="utf-8")) for s in srcs], checker)
    print(json.dumps(out))
