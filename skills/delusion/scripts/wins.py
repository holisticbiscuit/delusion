"""Wins log and taste profile: what won before, so the next run starts from it.

  python wins.py add --lens speed --task "count pairs" --won "grid hash" --lost "kd-tree, numpy" --gain "400x"
  python wins.py show --lens speed            past winners for a lens (this project first, then global) + taste
  python wins.py taste --lens web --pick "dark, dense" --over "light, airy" --why "reads faster"
  python wins.py moves --lens speed           winners ranked by how often they won (the proven moves)
  python wins.py add ... --host prototype --score 0.8   wrap mode's host skill; score = achieved / target (1 = hit)
  python wins.py show --lens web --host prototype       only runs that wrapped this host
  python wins.py scores [--lens speed]        delusion score per lens: runs, median, share of hits
  python wins.py add ... --why "<judge reason>"         stored as `| why: ...` (last field)
  python wins.py scores                       also prints a suggested aim per lens (needs >= 3 scored runs)
  python wins.py accepted --lens ideas --task "t" --kinds "bug:3/4,feature:5/20,tool:2/6"   accepted/proposed per idea kind
  python wins.py kinds --lens ideas           acceptance rate per kind over all accepted lines, best first
  python wins.py wall --lens speed --task "t" --route "numba jit" --why "no compiler"   a dead route (walls.md)
  python wins.py walls --lens speed           list the walls for a lens (show prints the last 8)
  python wins.py moves --lens speed           (decayed) weight = 0.5^(age/180 days); env DELUSION_HALFLIFE_DAYS overrides
  python wins.py export --out wins-export.md  global log, task column replaced by `-`, safe to share
  python wins.py import --file wins-export.md append lines not yet in the global log, tagged `| src: import`
  python wins.py --selftest

Logs: ./.delusion/wins.md (this project) and $DELUSION_HOME/wins.md (global, default ~/.delusion). `add` writes
both. Taste: $DELUSION_HOME/taste.md. Lines: `date | lens | task | won: X | lost: Y | gain[ | host: H][ | score: S]`
(host, score, why go last, so older lines still parse). Also $DELUSION_HOME/walls.md and ./.delusion/walls.md.
"""
import argparse, collections, contextlib, datetime, io, os, sys, tempfile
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


def weight(date_str, today, half=180):
    """Age weight 0.5^(days/half); unparseable dates count fully."""
    try:
        return 0.5 ** (max(0, (today - datetime.date.fromisoformat(date_str.strip()[:10])).days) / half)
    except ValueError:
        return 1.0


def aim(median, n=3):
    if n < 3:
        return f"too few runs (n<{3})"
    return "aim one order lower first (x10 instead of x100)" if median < 0.3 else "inflate one order harder" if median > 1 else "keep"


def walls(lens):
    seen, out = set(), []
    for p in [Path(".delusion") / "walls.md", home() / "walls.md"]:
        if p.exists():
            for l in p.read_text(encoding="utf-8").splitlines():
                if l not in seen and (not lens or f"| {lens} |" in l):
                    seen.add(l); out.append(l)
    return out


def key(line):  # a line without task and import tag: exports and originals match
    return [x.strip() for i, x in enumerate(line.split("|")) if i != 2 and x.strip() != "src: import"]


def scores(lens):
    """Per lens: runs with a score, the median score and the share of hits (score >= 1)."""
    import statistics
    by = collections.defaultdict(list)
    for line in rows(lens):
        try:
            sc = float(field(line, "score"))
        except ValueError:
            continue
        by[line.split("|")[1].strip()].append(sc)
    return {k: {"runs": len(v), "median": round(statistics.median(v), 3), "hits": round(sum(x >= 1 for x in v) / len(v), 2)}
            for k, v in by.items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["add", "show", "taste", "moves", "scores", "accepted", "kinds", "wall", "walls", "export", "import"])
    for k in ["lens", "task", "won", "lost", "gain", "pick", "over", "why", "host", "score", "kinds", "route", "out", "file"]:
        ap.add_argument("--" + k, default="")
    a = ap.parse_args(argv)
    today = datetime.date.today().isoformat()
    if a.cmd == "add":
        line = f"{today} | {a.lens} | {a.task} | won: {a.won} | lost: {a.lost} | {a.gain}"
        line += f" | host: {a.host}" * bool(a.host) + f" | score: {a.score}" * bool(a.score)
        line += f" | why: {a.why}" * bool(a.why)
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
        w = walls(a.lens)
        if w:
            print("walls (dead routes, skip unless the reason no longer holds):\n" + "\n".join(w[-8:]))
    elif a.cmd == "scores":
        r = scores(a.lens)
        print("\n".join(f"{k}: {v['runs']} runs, median score {v['median']}, hits {v['hits']:.0%}\n  aim: {aim(v['median'], v['runs'])}"
                        for k, v in r.items()) or "no scored runs yet")
    elif a.cmd == "accepted":
        line = f"{today} | {a.lens} | {a.task} | accepted: " + ", ".join(k.strip().replace(":", " ", 1) for k in a.kinds.split(","))
        for p in logs():
            append(p, line)
        print(line)
    elif a.cmd == "kinds":
        t = collections.defaultdict(lambda: [0, 0])
        for x in rows(a.lens):
            for it in field(x, "accepted").split(","):
                try:
                    k, f = it.strip().rsplit(None, 1); n, m = f.split("/"); t[k][0] += int(n); t[k][1] += int(m)
                except ValueError:
                    pass
        print("\n".join(f"{k}: {n}/{m} = {n / m:.0%}" for k, (n, m) in sorted(t.items(), key=lambda i: -i[1][0] / max(i[1][1], 1)) if m)
              or "no accepted lines yet")
    elif a.cmd == "wall":
        line = f"{today} | {a.lens} | {a.task} | route: {a.route} | why: {a.why}"
        for p in [Path(".delusion") / "walls.md", home() / "walls.md"]:
            append(p, line)
        print(line)
    elif a.cmd == "walls":
        print("\n".join(walls(a.lens)) or "no walls yet")
    elif a.cmd == "export":
        keep = {"won", "lost", "host", "score"}
        g = home() / "wins.md"
        L = [x for x in g.read_text(encoding="utf-8").splitlines() if "| won:" in x] if g.exists() else []
        cut = lambda l: " | ".join(x.strip() if i != 2 else "-" for i, x in enumerate(l.split("|")) if i < 3 or ":" not in x or x.split(":")[0].strip() in keep)
        Path(a.out).write_text("".join(cut(l) + "\n" for l in L), encoding="utf-8")
        print(f"exported {len(L)} lines to {a.out}")
    elif a.cmd == "import":
        g = home() / "wins.md"
        have = {tuple(key(x)) for x in g.read_text(encoding="utf-8").splitlines()} if g.exists() else set()
        n = 0
        for l in Path(a.file).read_text(encoding="utf-8").splitlines():
            if len(l.split("|")) >= 4 and tuple(key(l)) not in have:
                append(g, l.rstrip() + " | src: import"); have.add(tuple(key(l))); n += 1
        print(f"imported {n} new lines")
    else:
        hl = float(os.environ.get("DELUSION_HALFLIFE_DAYS") or 180)
        c = collections.Counter()
        for x in rows(a.lens):
            if won(x):
                c[won(x)] += weight(x.split("|")[0], datetime.date.today(), hl)
        print("\n".join(f"{n:.1f}x  {w}" for w, n in c.most_common(10)) or "no wins yet")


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
            def out(*v):
                b = io.StringIO()
                with contextlib.redirect_stdout(b): main(list(v))
                return b.getvalue()
            assert scores("speed") == {} and isinstance(scores(""), dict)  # unscored lens used to crash
            assert "too few runs (n<3)" in out("scores", "--lens", "web")
            assert aim(0.2) == "aim one order lower first (x10 instead of x100)" and aim(1.5) == "inflate one order harder" and aim(0.5) == "keep"
            main(["add", "--lens", "web", "--task", "f", "--won", "x", "--score", "0.5", "--why", "judge said so"])
            assert rows("web")[-1].endswith("| score: 0.5 | why: judge said so") and "aim: keep" in out("scores", "--lens", "web")
            for t, k in [("t1", "bug:3/4,feature:5/20,tool:2/6"), ("t2", "bug:1/4")]:
                main(["accepted", "--lens", "ideas", "--task", t, "--kinds", k])
            assert "| accepted: bug 3/4, feature 5/20, tool 2/6" in rows("ideas")[0]
            ks = out("kinds", "--lens", "ideas").splitlines()
            assert [x.split(":")[0] for x in ks] == ["bug", "tool", "feature"] and "4/8" in ks[0], ks
            today = datetime.date(2026, 12, 17)
            assert weight("2026-12-17", today) == 1.0 and weight("junk", today) == 1.0
            assert abs(weight((today - datetime.timedelta(180)).isoformat(), today) - 0.5) < 1e-9
            old = (datetime.date.today() - datetime.timedelta(360)).isoformat()
            for t in "pq": append(home() / "wins.md", f"{old} | mv | {t} | won: old | lost: - | 1x")
            main(["add", "--lens", "mv", "--task", "r", "--won", "new"])
            assert out("moves", "--lens", "mv").splitlines()[:2] == ["1.0x  new", "0.5x  old"], out("moves", "--lens", "mv")
            os.environ["DELUSION_HALFLIFE_DAYS"] = "36000"
            assert out("moves", "--lens", "mv").startswith("2.0x  old")
            del os.environ["DELUSION_HALFLIFE_DAYS"]
            main(["wall", "--lens", "speed", "--task", "z", "--route", "numba jit", "--why", "no compiler"])
            assert (Path(d) / "home" / "walls.md").exists() and (Path(d) / ".delusion" / "walls.md").exists()
            assert "numba jit" in out("walls", "--lens", "speed") and "no compiler" in out("walls", "--lens", "speed")
            assert out("walls", "--lens", "web").strip() == "no walls yet" or "numba" not in out("walls", "--lens", "web")
            sh = out("show", "--lens", "speed")
            assert "walls (dead routes, skip unless the reason no longer holds):" in sh and "numba jit" in sh
            main(["add", "--lens", "speed", "--task", "secret-task-xyz", "--won", "w1", "--lost", "l1", "--gain", "5x", "--why", "private reason"])
            main(["export", "--out", "exp.md"])
            ex = Path("exp.md").read_text(encoding="utf-8")
            assert "secret-task-xyz" not in ex and "private reason" not in ex and "won: w1" in ex and "| - |" in ex, ex
            os.environ["DELUSION_HOME"] = str(Path(d) / "home2")
            main(["import", "--file", "exp.md"])
            g = (Path(d) / "home2" / "wins.md").read_text(encoding="utf-8").splitlines()
            assert g and all(x.endswith("| src: import") for x in g) and len(g) == len(set(g)), g
            assert "imported 0" in out("import", "--file", "exp.md") and len(g) == len((Path(d) / "home2" / "wins.md").read_text(encoding="utf-8").splitlines())
        finally:
            os.chdir(cwd)
    print("selftest ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        selftest()
    else:
        main()
