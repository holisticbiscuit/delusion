"""Hidden checker for the prompt task. Usage: python check.py <dir with prompt.txt>  -> JSON on stdout.
10 hidden cases (cases.json), 3 runs each through Claude Haiku, item-level F1 (scorer.py), via promptlab.py."""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "skills" / "delusion" / "scripts"))
import promptlab  # noqa: E402
import scorer  # noqa: E402

if __name__ == "__main__":
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    prompt = (Path(sys.argv[1]) / "prompt.txt").read_text(encoding="utf-8")
    r = promptlab.lab(prompt, cases, scorer.score, reps=3, jobs=8)
    print(json.dumps({"task": "prompt", "f1": r["mean"], "sd_runs": r["sd_runs"], "worst_case": r["worst_case"],
                      "per_case": r["per_case"], "words": len(prompt.split())}))
