"""Wins log and taste profile: what won before, so the next run starts from it.

  python wins.py add --lens speed --task "count pairs" --won "grid hash" --lost "kd-tree, numpy" --gain "400x"
  python wins.py show --lens speed            past winners for a lens (this project first, then global) + taste
  python wins.py taste --lens web --pick "dark, dense" --over "light, airy" --why "reads faster"
  python wins.py moves --lens speed           winners ranked by how often they won (the proven moves)
  python wins.py add ... --host prototype --score 0.8   wrap mode's host skill; score = achieved / target (1 = hit)
  python wins.py show --lens web --host prototype       only runs that wrapped this host
  python wins.py scores [--lens speed]        delusion score per lens: runs, median, share of hits
  python wins.py --selftest

Logs: ./.delusion/wins.md (this project) and $DELUSION_HOME/wins.md (global, default ~/.delusion). `add` writes
both. Taste: $DELUSION_HOME/taste.md. Lines: `date | lens | task | won: X | lost: Y | gain[ | host: H][ | score: S]`
(host and score go last, so older lines still parse).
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


def field(line, key):
    for part in line.split("|"):
        part = part.strip()
        if part.startswith(key + ":"):
            return part[len(key) + 1:].strip()
    return ""


def won(line):
    return field(line, "won")


def scores(lens):
    """Per lens: runs with a score, the median score and the share of hits (score >= 1)."""
    import statistics
    by = collections.defaultdict(list)
    for line in rows(lens):
        try:
            by[line.split("|")[1].strip()].append(float(field(line, "score")))
        except ValueError:
            pass
    return {k: {"runs": len(v), "median": round(statistics.median(v), 3), "hits": round(sum(x >= 1 for x in v) / len(v), 2)}
            for k, v in by.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "show", "taste", "moves", "scores"])
    for k in ["lens", "task", "won", "lost", "gain", "pick", "over", "why", "host", "score"]:
        ap.add_argument("--" + k, default="")
    a = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    if a.cmd == "add":
        line = f"{today} | {a.lens} | {a.task} | won: {a.won} | lost: {a.lost} | {a.gain}"
        line += f" | host: {a.host}" * bool(a.host) + f" | score: {a.score}" * bool(a.score)
        for p in logs():
            append(p, line)
        print(line)
    elif a.cmd == "taste":
        append(home() / "taste.md", f"{today} | {a.lens} | picked: {a.pick} | over: {a.over} | why: {a.why}")
    elif a.cmd == "show":
        r = [x for x in rows(a.lens) if not a.host or field(x, "host") == a.host]
        print("\n".join(r[-15:]) if r else f"no wins logged for lens {a.lens!r}" + f" and host {a.host!r}" * bool(a.host) + " yet")
        t = home() / "taste.md"
        if t.exists():
            mine = [x for x in t.read_text(encoding="utf-8").splitlines() if not a.lens or f"| {a.lens} |" in x]
            if mine:
                print("taste:\n" + "\n".join(mine[-8:]))
    elif a.cmd == "scores":
        r = scores(a.lens)
        print("\n".join(f"{k}: {v['runs']} runs, median score {v['median']}, hits {v['hits']:.0%}" for k, v in r.items())
              or "no scored runs yet")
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
            assert len(rows("speed")) == 2 and len(rows("web")) == 1 and len(rows("")) == 3, rows("")  # before d, e
            assert (Path(d) / ".delusion" / "wins.md").exists() and (Path(d) / "home" / "wins.md").exists()
            assert won(rows("speed")[0]) == "table"
            main(["add", "--lens", "web", "--task", "d", "--won", "dense", "--host", "prototype", "--score", "1.2"])
            main(["add", "--lens", "web", "--task", "e", "--won", "airy", "--score", "0.4"])
            assert won(rows("web")[1]) == "dense" and field(rows("web")[1], "host") == "prototype"
            assert scores("web") == {"web": {"runs": 2, "median": 0.8, "hits": 0.5}}, scores("web")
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
