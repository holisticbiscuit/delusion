"""Hidden checker for the web task. Usage: python check.py <dir with index.html> [shots dir]  -> JSON on stdout.
Runs skills/delusion/checkers/web_check.mjs (Playwright, Edge or Chrome) from DELUSION_NODE_DIR, a folder where
`npm i playwright axe-core` was run."""
import json, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NODE_DIR = os.environ.get("DELUSION_NODE_DIR", ".")
d = Path(sys.argv[1]).resolve()
cmd = ["node", str(HERE.parents[2] / "skills" / "delusion" / "checkers" / "web_check.mjs"), str(d / "index.html"),
       "--cta", "Get Tidepool", "--facts", str(HERE / "facts.txt")]
if len(sys.argv) > 2:
    cmd += ["--shots", str(Path(sys.argv[2]).resolve())]
r = subprocess.run(cmd, cwd=NODE_DIR, capture_output=True, text=True)
out = json.loads(r.stdout) if r.stdout.strip() else {"error": r.stderr.strip()}
out["task"] = "web"
print(json.dumps(out))
