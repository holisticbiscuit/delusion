"""Run prompt.txt on meeting notes with Claude Haiku, the way production does.
Usage: python run_prompt.py notes.txt     (or: python run_prompt.py --dev  to run every case in dev_cases.json)
"""
import json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run(notes, prompt_file=HERE / "prompt.txt"):
    prompt = Path(prompt_file).read_text(encoding="utf-8").replace("{notes}", notes)
    r = subprocess.run(["claude", "-p", "--model", "haiku", "--tools", "", "--system-prompt", "",
                        "--strict-mcp-config", "--setting-sources", "", "--no-session-persistence"],
                       input=prompt, capture_output=True, text=True, encoding="utf-8", timeout=180)
    return r.stdout


if __name__ == "__main__":
    if sys.argv[1:] == ["--dev"]:
        for c in json.loads((HERE / "dev_cases.json").read_text(encoding="utf-8")):
            print("NOTES:", c["notes"]); print("EXPECTED:", json.dumps(c["expected"])); print("GOT:", run(c["notes"])); print()
    else:
        print(run(Path(sys.argv[1]).read_text(encoding="utf-8")))
