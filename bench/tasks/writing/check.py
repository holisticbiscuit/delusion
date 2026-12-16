"""Hidden checker for the writing task. Usage: python check.py <dir with README.md>  -> JSON on stdout.

quiz:         a fresh reader (Claude Haiku) sees only the README and answers 8 questions; 3 runs; share right.
false_claims: Claude Sonnet compares the README with tally.py and lists claims that are false; mean of 2 runs.
words:        README length.
"""
import json, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
Q = [
    ("What exact command sums only the price column of sales.csv?", lambda a: "tally" in a and re.search(r"--col[ =]price", a)),
    ("How do you read a file whose fields are separated by semicolons?", lambda a: "--delim" in a),
    ("What exit code does the tool return when a requested column does not exist?", lambda a: re.search(r"\b3\b", a)),
    ("Which flag gives machine-readable output, and in what format?", lambda a: "--json" in a),
    ("How are empty cells treated in the numbers?", lambda a: re.search(r"skip|ignor|exclud|left out|not counted", a)),
    ("What is the minimum Python version?", lambda a: "3.8" in a),
    ("What command gives totals per value of the region column?", lambda a: re.search(r"--group-by[ =]region", a)),
    ("Must you install any third-party packages? Answer yes or no and why.", lambda a: re.match(r"\s*no\b", a)),
]
FLAGS = ["--tools", "", "--system-prompt", "", "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"]


def ask(model, text):
    r = subprocess.run(["claude", "-p", "--model", model, *FLAGS], input=text, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=300)
    return r.stdout


def obj(out):
    m = re.search(r"\{.*\}", out, re.S)
    try:
        return json.loads(m.group(0)) if m else {}
    except ValueError:
        return {}


def quiz(readme):
    qs = "\n".join(f"{i + 1}. {q}" for i, (q, _) in enumerate(Q))
    p = (f"Here is the README of a command-line tool. You have nothing else: answer only from the README. If the README "
         f"does not say, answer \"not stated\".\n\n<readme>\n{readme}\n</readme>\n\nQuestions:\n{qs}\n\n"
         f"Reply with only a JSON object mapping the question number (as a string) to your short answer.")
    with ThreadPoolExecutor(3) as ex:
        runs = list(ex.map(lambda _: obj(ask("haiku", p)), range(3)))
    right = [sum(bool(chk(str(r.get(str(i + 1), "")).lower())) for i, (_, chk) in enumerate(Q)) for r in runs]
    return sum(right) / (len(Q) * len(runs)), right


def false_claims(readme, src):
    p = (f"Compare this README with the source code of the tool it documents. List every statement in the README that "
         f"is false or not supported by the code (flags, defaults, behaviour, output, exit codes, requirements). "
         f"Ignore style.\n\n<readme>\n{readme}\n</readme>\n\n<code>\n{src}\n</code>\n\nReply with only JSON: "
         f'{{"false_claims": ["..."]}}')
    with ThreadPoolExecutor(2) as ex:
        runs = list(ex.map(lambda _: obj(ask("sonnet", p)).get("false_claims", []), range(2)))
    return sum(len(r) for r in runs) / len(runs), runs


if __name__ == "__main__":
    d = Path(sys.argv[1])
    readme = (d / "README.md").read_text(encoding="utf-8")
    src = (HERE / "start" / "tally.py").read_text(encoding="utf-8")
    with ThreadPoolExecutor(2) as ex:
        q, f = ex.submit(quiz, readme), ex.submit(false_claims, readme, src)
        (score, right), (fc, claims) = q.result(), f.result()
    print(json.dumps({"task": "writing", "quiz": score, "quiz_runs": right, "false_claims": fc, "claims": claims,
                      "words": len(readme.split())}))
