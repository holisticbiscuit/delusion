"""Wins log and taste profile: what won before, so the next run starts from it.

  python wins.py add --lens speed --task "count pairs" --won "grid hash" --lost "kd-tree, numpy" --gain "400x"
  python wins.py show --lens speed            past winners for a lens (this project first, then global) + taste
  python wins.py taste --lens web --pick "dark, dense" --over "light, airy" --why "reads faster"
  python wins.py moves --lens speed           winners ranked by how often they won (the proven moves)
  python wins.py --selftest

Logs: ./.delusion/wins.md (this project) and $DELUSION_HOME/wins.md (global, default ~/.delusion). `add` writes
both. Taste: $DELUSION_HOME/taste.md. Lines: `date | lens | task | won: X | lost: Y | gain`.
"""
import argparse, collections, datetime, os, sys, tempfile
from pathlib import Path


def home():
    return Path(os.environ.get("DELUSION_HOME") or Path.home() / ".delusion")


def logs():
    return [Path(".delusion") / "wins.md", home() / "wins.md"]


def append(path, line):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line.replace("\n", " ") + "\n")


def rows(lens):
    seen, out = set(), []
    for p in logs():
        if p.exists():
            for line in p.read_text(encoding="utf-8").splitlines():
                parts = [x.strip() for x in line.split("|")]
                if len(parts) >= 4 and (not lens or parts[1].lower() == lens.lower()) and line not in seen:
                    seen.add(line); out.append(line)
    return out


def won(line):
    for part in line.split("|"):
        part = part.strip()
        if part.startswith("won:"):
            return part[4:].strip()
    return ""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "show", "taste", "moves"])
    for k in ["lens", "task", "won", "lost", "gain", "pick", "over", "why"]:
        ap.add_argument("--" + k, default="")
    a = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    if a.cmd == "add":
        line = f"{today} | {a.lens} | {a.task} | won: {a.won} | lost: {a.lost} | {a.gain}"
        for p in logs():
            append(p, line)
        print(line)
    elif a.cmd == "taste":
        append(home() / "taste.md", f"{today} | {a.lens} | picked: {a.pick} | over: {a.over} | why: {a.why}")
    elif a.cmd == "show":
        r = rows(a.lens)
        print("\n".join(r[-15:]) if r else f"no wins logged for lens {a.lens!r} yet")
        t = home() / "taste.md"
        if t.exists():
            mine = [x for x in t.read_text(encoding="utf-8").splitlines() if not a.lens or f"| {a.lens} |" in x]
            if mine:
                print("taste:\n" + "\n".join(mine[-8:]))
    else:
        c = collections.Counter(won(x) for x in rows(a.lens) if won(x))
        print("\n".join(f"{n}x  {w}" for w, n in c.most_common(10)) or "no wins yet")


def selftest():
    with tempfile.TemporaryDirectory() as d:
        os.environ["DELUSION_HOME"] = str(Path(d) / "home")
        cwd = os.getcwd(); os.chdir(d)
        try:
            main(["add", "--lens", "speed", "--task", "a", "--won", "table", "--lost", "loop", "--gain", "9x"])
            main(["add", "--lens", "speed", "--task", "b", "--won", "table", "--gain", "3x"])
            main(["add", "--lens", "web", "--task", "c", "--won", "minimal"])
            assert len(rows("speed")) == 2 and len(rows("web")) == 1 and len(rows("")) == 3, rows("")
            assert (Path(d) / ".delusion" / "wins.md").exists() and (Path(d) / "home" / "wins.md").exists()
            assert won(rows("speed")[0]) == "table"
            main(["taste", "--lens", "web", "--pick", "dark", "--over", "light", "--why", "contrast"])
            assert "dark" in (Path(d) / "home" / "taste.md").read_text()
        finally:
            os.chdir(cwd)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        main()
