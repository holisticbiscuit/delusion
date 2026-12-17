"""Proof kit: the small calculations a delusion run needs to report a result it can stand behind.

  python kit.py ci 1.21 1.25 1.19 [...]              bootstrap 95% interval of the median (lucky-winner guard)
  python kit.py judges votes.txt                      blind-judge tally with both orders (A/B win only if it holds)
  python kit.py pareto cands.json --min cpu --max snr  the candidates no other candidate beats on every axis
  python kit.py similar a.txt b.txt c.txt             near-copy drafts (word 3-gram Jaccard >= 0.6)
  python kit.py size file ...                         complexity guard: lines, words, bytes; Python: branches, depth
  python kit.py bank <label> "<numbers>" file ...     save a new best to .delusion/checkpoints/<n>-<label>/ with numbers.txt
  python kit.py worse before.json after.json --min cpu --max snr   every axis that moved the wrong way (regression ledger)
  python kit.py state [key=value ...]                 save or show the loop state (.delusion/state.json) for /delusion resume
  python kit.py doctor                                one line per setup check (ok/MISSING/WARN + what to do); exit 1 if MISSING
  python kit.py compare <checkpoint_dir>              same skill version and machine as that bank? exit 1 on mismatch
  python kit.py lock <checker files...>               hash the checkers into .delusion/checker.lock (CRLF-insensitive)
  python kit.py verify                                re-hash: `checker unchanged` or `CHANGED: <path>`; exit 1 if changed
  python kit.py floor <bytes>                         memcpy-bandwidth floor: seconds to touch every byte once
  python kit.py degrade <file> --out <file>           clearly worse copy of a text file (calibration pair for the judges)
  python kit.py similar a.txt b.txt --archive <dir>   also compare each file against every .md/.txt in that dir
  python kit.py archive <file> [--dir <dir>]          copy a final idea list to $DELUSION_HOME/ideas with a dated name
  python kit.py history [--html out.html]             scoreboard history as a table; --html writes the run report page
  python kit.py stop                                  report from the last banked best (numbers.txt + saved state)
  python kit.py estimate --tier standard [--lens web] step list with rough minutes and judge-call count
  python kit.py --selftest

votes.txt: one line per judge call: `<pair> <order> <winner>`, e.g. `final-vs-orig AB A` (order AB means the first
shown was A). Each pair should be judged in both orders by 3 judges. A version wins a pair only with a majority in
BOTH orders; anything else is a tie, and a tie is not a win.
cands.json: [{"name": "os4", "cpu": 12.1, "snr": 96}, ...]
"""
import ast, hashlib, html, json, os, platform, random, re, shutil, statistics, sys, tempfile, time
from datetime import datetime, timedelta
from pathlib import Path


def ci(xs, n=4000, seed=0):
    rnd = random.Random(seed)
    meds = sorted(statistics.median(rnd.choices(xs, k=len(xs))) for _ in range(n))
    return statistics.median(xs), meds[int(0.025 * n)], meds[int(0.975 * n) - 1]


def judges(lines):
    tally = {}
    for line in lines:
        p = line.split()
        if len(p) == 3:
            tally.setdefault(p[0], {}).setdefault(p[1].upper(), []).append(p[2].upper())
    out = {}
    for pair, orders in tally.items():
        maj = {}
        for order, votes in orders.items():
            a = votes.count("A")
            maj[order] = "A" if a * 2 > len(votes) else "B" if a * 2 < len(votes) else "tie"
        verdict = maj.get("AB") if len(maj) == 2 and maj.get("AB") == maj.get("BA") else "tie"
        out[pair] = {"verdict": verdict, "orders": maj, "votes": {k: len(v) for k, v in orders.items()},
                     "note": "" if len(maj) == 2 else "judge both orders"}
    return out


def pareto(cands, lo, hi):
    def better(a, b):  # a dominates b
        ge = all(a[k] <= b[k] for k in lo) and all(a[k] >= b[k] for k in hi)
        gt = any(a[k] < b[k] for k in lo) or any(a[k] > b[k] for k in hi)
        return ge and gt
    return [c for c in cands if not any(better(o, c) for o in cands if o is not c)]


def grams(text):
    w = re.findall(r"\w+", text.lower())
    return {tuple(w[i:i + 3]) for i in range(max(0, len(w) - 2))}


def similar(texts, limit=0.6):
    g = [grams(t) for t in texts]
    out = []
    for i in range(len(g)):
        for j in range(i + 1, len(g)):
            s = len(g[i] & g[j]) / max(1, len(g[i] | g[j]))
            out.append((i, j, round(s, 3), s >= limit))
    return out


def size(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    r = {"file": str(path), "lines": text.count("\n") + 1, "words": len(text.split()), "bytes": len(text.encode())}
    if str(path).endswith(".py"):
        try:
            tree = ast.parse(text)
            kinds = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp, ast.IfExp, ast.comprehension)
            r["branches"] = sum(isinstance(n, kinds) for n in ast.walk(tree))

            def depth(n, d=0):
                nest = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.FunctionDef, ast.ClassDef)
                return max([depth(c, d + isinstance(c, nest)) for c in ast.iter_child_nodes(n)], default=d)
            r["max_depth"] = depth(tree)
        except SyntaxError:
            pass
    return r


def bank(label, numbers, files, root=".delusion/checkpoints"):
    """Copy the files of a new best plus its numbers into the next numbered checkpoint; returns its folder."""
    base = Path(root)
    base.mkdir(parents=True, exist_ok=True)
    n = 1 + max([int(d.name.split("-")[0]) for d in base.iterdir() if d.is_dir() and d.name.split("-")[0].isdigit()],
                default=0)
    safe = re.sub(r"[^\w.-]+", "_", label)
    dst = base / f"{n}-{safe}"
    dst.mkdir()
    for f in files:
        (dst / Path(f).name).write_bytes(Path(f).read_bytes())
    (dst / "numbers.txt").write_text(numbers + "\n", encoding="utf-8")
    (dst / "skill.txt").write_text(skill_version() + "\n", encoding="utf-8")
    (dst / "env.json").write_text(json.dumps(fingerprint(), indent=1), encoding="utf-8")
    return dst


def worse(before, after, lo, hi):
    """Axes that moved the wrong way, however little: lo axes that rose, hi axes that fell."""
    out = [f"{k}: {before[k]} -> {after[k]}" for k in lo if k in before and k in after and after[k] > before[k]]
    return out + [f"{k}: {before[k]} -> {after[k]}" for k in hi if k in before and k in after and after[k] < before[k]]


def state(pairs, path=".delusion/state.json"):
    """Merge key=value pairs into the saved loop state and return it; no pairs: just return it."""
    f = Path(path)
    st = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    if pairs:
        st.update(p.split("=", 1) for p in pairs)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(st, indent=1), encoding="utf-8")
        with open(f.parent / "history.jsonl", "a", encoding="utf-8") as h:
            h.write(json.dumps({"t": datetime.now().isoformat(timespec="seconds"), **dict(p.split("=", 1) for p in pairs)}) + "\n")
    return st


def skill_version():
    here = Path(__file__).resolve()
    try:
        return json.loads((here.parents[3] / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError, IndexError):
        pass
    try:
        m = re.search(r"^Skill:\s+delusion (\S+)", (here.parent.parent / "SKILL.md").read_text(encoding="utf-8"), re.M)
        return m.group(1) if m else "unknown"
    except OSError:
        return "unknown"


def fingerprint():
    return {"cpu": platform.processor() or platform.machine(), "cores": os.cpu_count(),
            "os": platform.system() + " " + platform.release(), "python": platform.python_version()}


def compare(d):
    """Mismatches between a checkpoint's skill.txt/env.json and now; empty list = comparable."""
    d, out = Path(d), []
    try:
        old = (d / "skill.txt").read_text(encoding="utf-8").strip()
        if old != skill_version():
            out.append(f"skill {old} -> {skill_version()}: re-measure before comparing")
        env, now = json.loads((d / "env.json").read_text(encoding="utf-8")), fingerprint()
        out += [f"{k} {env.get(k)} -> {now[k]}: numbers not comparable" for k in now if env.get(k) != now[k]]
    except (OSError, ValueError) as e:
        out.append(f"cannot read skill.txt/env.json in {d.name}: {type(e).__name__}")
    return out


def _digest(p):
    return hashlib.sha256(Path(p).read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")).hexdigest()


def lock(paths, out=".delusion/checker.lock"):
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps({str(p): _digest(p) for p in paths}, indent=1), encoding="utf-8")


def verify(path=".delusion/checker.lock"):
    changed = []
    for f, h in json.loads(Path(path).read_text(encoding="utf-8")).items():
        try:
            if _digest(f) != h:
                changed.append(f)
        except OSError:
            changed.append(f)
    return changed


def bandwidth():
    """Bytes/s of a 64 MB copy, best of 5 (numpy if present)."""
    n = 64 * 2**20
    try:
        import numpy
        buf = numpy.zeros(n, dtype=numpy.uint8); cp = buf.copy
    except ImportError:
        buf = bytearray(n); cp = lambda: bytes(buf)
    best = float("inf")
    for _ in range(5):
        t = time.perf_counter(); cp(); best = min(best, time.perf_counter() - t)
    return n / best


def floor(nbytes, bw=None):
    return nbytes / (bw or bandwidth())


def degrade(text, seed=0):
    """Worse copy: drop the middle third of paragraphs, swap every 7th word pair (seed unused: deterministic)."""
    paras = re.split(r"\n\s*\n", text)
    k = len(paras) // 3
    if len(paras) >= 3:
        paras = paras[:k] + paras[len(paras) - k:]
    out = []
    for p in paras:
        t = re.split(r"(\s+)", p)  # words at even indexes, separators at odd
        w = list(range(0, len(t), 2))
        for i in range(6, len(w) - 1, 7):
            t[w[i]], t[w[i + 1]] = t[w[i + 1]], t[w[i]]
        out.append("".join(t))
    return "\n\n".join(out)


def archive(path, dest=None):
    d = Path(dest) if dest else Path(os.environ.get("DELUSION_HOME") or Path.home() / ".delusion") / "ideas"
    d.mkdir(parents=True, exist_ok=True)
    out = d / f"{datetime.now():%Y-%m-%d}-{Path(path).name}"
    out.write_text(Path(path).read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    return out


def history(path=".delusion/history.jsonl"):
    f = Path(path)
    return [json.loads(x) for x in f.read_text(encoding="utf-8").splitlines() if x.strip()] if f.exists() else []


def minutes_since(rows, now=None):
    return int(((now or datetime.now()) - datetime.fromisoformat(rows[-1]["t"])).total_seconds() // 60)


def last_bank(root=".delusion/checkpoints"):
    r = Path(root)
    ds = [d for d in r.iterdir() if d.is_dir() and d.name.split("-")[0].isdigit()] if r.is_dir() else []
    return max(ds, key=lambda d: int(d.name.split("-")[0]), default=None)


def report_html(rows, bank_dir=None):
    pts = []
    for i, r in enumerate(rows):
        m = re.search(r"-?\d+(?:\.\d+)?", str(r.get("best", "")))
        if m:
            pts.append((i, float(m.group())))
    svg = ""
    if pts:
        lo, hi = min(y for _, y in pts), max(y for _, y in pts)
        X = lambda i: 20 + 560 * i / max(1, len(rows) - 1)
        Y = lambda y: 180 - 160 * (y - lo) / ((hi - lo) or 1)
        line = " ".join(f"{X(i):.1f},{Y(y):.1f}" for i, y in pts)
        dots = "".join(f'<circle cx="{X(i):.1f}" cy="{Y(y):.1f}" r="3"><title>{y:g}</title></circle>' for i, y in pts)
        svg = (f'<svg viewBox="0 0 600 200" width="600" height="200"><polyline fill="none" stroke="#06c" stroke-width="2" '
               f'points="{line}"/>{dots}<text x="20" y="12" font-size="11">best: {lo:g} .. {hi:g}</text></svg>')
    cols = list(dict.fromkeys(k for r in rows for k in r))
    tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in cols) + "</tr>" for r in rows)
    th = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    nums = ""
    if bank_dir and (Path(bank_dir) / "numbers.txt").exists():
        nums = f"<h2>Latest numbers ({html.escape(Path(bank_dir).name)})</h2><pre>{html.escape((Path(bank_dir) / 'numbers.txt').read_text(encoding='utf-8'))}</pre>"
    return (f'<!doctype html><html><head><meta charset="utf-8"><title>delusion run report</title>'
            f'<style>body{{font:14px sans-serif;margin:2em}}td,th{{border:1px solid #999;padding:2px 8px}}</style></head><body>'
            f"<h1>delusion run report</h1>{svg}<table><tr>{th}</tr>{tr}</table>{nums}</body></html>")


def doctor():
    out = []
    add = lambda ok, name, good, bad, level="WARN": out.append(("ok" if ok else level, name, good if ok else bad))
    add(sys.version_info >= (3, 10), "python >= 3.10", platform.python_version(), "install Python 3.10 or newer", "MISSING")
    try:
        import numpy
        add(True, "numpy", numpy.__version__, "")
    except ImportError:
        add(False, "numpy", "", "pip install numpy (race.py uses it for one attack)")
    add(bool(shutil.which("claude")), "claude on PATH", "judge.py default runner", "install Claude Code CLI: judge.py needs it", "MISSING")
    other = [c for c in ("codex", "gemini", "copilot") if shutil.which(c)]
    add(bool(other), "second model CLI", f"found {other[0] if other else ''}: use --runner2 {other[0] if other else ''}",
        "none of codex, gemini, copilot: judges all come from one family")
    add(bool(shutil.which("node")), "node on PATH", "web_check.mjs can run", "install Node.js for web_check.mjs")
    for name, d, lvl in (("$DELUSION_HOME writable", Path(os.environ.get("DELUSION_HOME") or Path.home() / ".delusion"), "MISSING"),
                         ("./.delusion writable", Path(".delusion"), "WARN")):
        try:
            d.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=d):
                pass
            add(True, name, "", "")
        except OSError:
            add(False, name, "", "fix permissions or set DELUSION_HOME to a writable folder", lvl)
    return out


def estimate(tier):
    q = [("target", 1), ("check", 1)]
    std = [("log + checker", 2), ("references", 3), ("drafts", 5), ("use for real", 2), ("judge", 3),
           ("red team + user", 3), ("critique", 3), ("ablate", 2)]
    mx = [("other-model draft", 5), ("critique rounds", 6), ("field test", 5)]
    return q if tier == "quick" else std if tier == "standard" else std + mx


def selftest():
    m, lo, hi = ci([10, 11, 12, 13, 14])
    assert m == 12 and lo <= 12 <= hi and lo >= 10 and hi <= 14
    v = judges(["p AB A", "p AB A", "p AB B", "p BA A", "p BA A", "p BA A", "q AB A", "q AB A", "q AB A",
                "q BA B", "q BA B", "q BA B", "r AB A"])
    assert v["p"]["verdict"] == "A" and v["q"]["verdict"] == "tie" and v["r"]["verdict"] == "tie", v
    c = [{"n": "a", "cpu": 1, "q": 1}, {"n": "b", "cpu": 2, "q": 3}, {"n": "c", "cpu": 3, "q": 2}]
    assert [x["n"] for x in pareto(c, ["cpu"], ["q"])] == ["a", "b"]
    s = similar(["the cat sat on the mat today", "the cat sat on the mat today!", "a dog ran far away from home"])
    assert s[0][3] and not s[1][3] and not s[2][3], s
    assert size(__file__)["branches"] > 5
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "w.py"); f.write_text("x = 1")
        a, b = bank("first", "alias -80 dB", [f], Path(d, "cp")), bank("next best", "alias -95 dB", [f], Path(d, "cp"))
        assert a.name == "1-first" and b.name == "2-next_best" and (b / "w.py").exists(), (a, b)
        assert (b / "numbers.txt").read_text().strip() == "alias -95 dB"
        sf = Path(d, "s", "state.json")
        state(["round=2", "best=-80 dB"], sf); st = state(["round=3", "next=critic"], sf)
        assert st == {"round": "3", "best": "-80 dB", "next": "critic"} and state([], sf) == st, st
    w = worse({"cpu": 10, "snr": 90, "bytes": 5}, {"cpu": 11, "snr": 95, "bytes": 5}, ["cpu", "bytes"], ["snr"])
    assert w == ["cpu: 10 -> 11"], w
    # v2.3 additions
    assert isinstance(skill_version(), str) and skill_version()
    fp = fingerprint(); assert set(fp) == {"cpu", "cores", "os", "python"} and platform.node() not in json.dumps(fp)
    d = doctor(); assert all(len(x) == 3 and x[0] in ("ok", "MISSING", "WARN") for x in d) and d[0][0] == "ok", d
    assert floor(10**9, bw=10**10) == 0.1 and bandwidth() > 0
    doc = "\n\n".join(" ".join(f"w{p}x{i}" for i in range(20)) for p in range(6))
    dg = degrade(doc); assert len(dg) < len(doc) and dg != doc and dg == degrade(doc)
    est = estimate("standard"); assert sum(m for _, m in est) == 23 and len(estimate("max")) == 11 and len(estimate("quick")) == 2
    with tempfile.TemporaryDirectory() as d:
        f = Path(d, "w.py"); f.write_text("x = 1")
        b = bank("v", "n 1", [f], Path(d, "cp2"))
        assert (b / "skill.txt").read_text().strip() == skill_version() and compare(b) == [], compare(b)
        e = json.loads((b / "env.json").read_text()); e["cpu"] = "other"; (b / "env.json").write_text(json.dumps(e))
        (b / "skill.txt").write_text("0.0.1")
        c = compare(b); assert len(c) == 2 and "re-measure" in c[0] and "not comparable" in c[1], c
        k = Path(d, "chk.py"); k.write_bytes(b"a = 1\nb = 2\n"); lk = Path(d, "l", "checker.lock")
        lock([k], lk); assert verify(lk) == []
        k.write_bytes(b"a = 1\r\nb = 2\r\n"); assert verify(lk) == [], "CRLF is not a change"
        k.write_bytes(b"a = 1\nb = 3\n"); assert verify(lk) == [str(k)]
        k.unlink(); assert verify(lk) == [str(k)]
        sf = Path(d, "s2", "state.json"); state(["round=1", "best=3.5 dB"], sf); state(["round=2", "best=4.5 dB"], sf)
        h = history(Path(d, "s2", "history.jsonl")); assert [r["round"] for r in h] == ["1", "2"] and "t" in h[0], h
        assert minutes_since(h, datetime.fromisoformat(h[-1]["t"]) + timedelta(minutes=7)) == 7
        assert last_bank(Path(d, "cp2")) == b and last_bank(Path(d, "none")) is None
        page = report_html(h, b); assert "<svg" in page and "4.5 dB" in page and "n 1" in page and "<script" not in page
        arc = Path(d, "arc"); arc.mkdir(); (arc / "old.md").write_text("the cat sat on the mat today")
        a = archive(f, Path(d, "ideas")); assert a.exists() and a.name.endswith("-w.py"), a
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["--selftest"]:
        selftest()
    elif a and a[0] == "ci":
        print("median %.6g  95%% CI %.6g .. %.6g" % ci([float(x) for x in a[1:]]))
    elif a and a[0] == "judges":
        print(json.dumps(judges(Path(a[1]).read_text().splitlines()), indent=1))
    elif a and a[0] == "pareto":
        lo = [a[i + 1] for i, x in enumerate(a) if x == "--min"]
        hi = [a[i + 1] for i, x in enumerate(a) if x == "--max"]
        print(json.dumps(pareto(json.loads(Path(a[1]).read_text()), lo, hi), indent=1))
    elif a and a[0] == "similar":
        arc = a.index("--archive") if "--archive" in a else None
        files = a[1:arc] if arc else a[1:]
        extra = sorted(p for p in Path(a[arc + 1]).iterdir() if p.suffix in (".md", ".txt")) if arc else []
        names = files + [str(p) for p in extra]
        for i, j, s, near in similar([Path(p).read_text(encoding="utf-8", errors="replace") for p in names]):
            if i < len(files):
                print(f"{names[i]} ~ {names[j]}: {s}" + ("  NEAR-COPY: replace one" if near else ""))
    elif a and a[0] == "size":
        for p in a[1:]:
            print(json.dumps(size(p)))
    elif a and a[0] == "bank" and len(a) >= 4:
        print(bank(a[1], a[2], a[3:]))
    elif a and a[0] == "worse" and len(a) >= 3:
        lo = [a[i + 1] for i, x in enumerate(a) if x == "--min"]
        hi = [a[i + 1] for i, x in enumerate(a) if x == "--max"]
        print("\n".join(worse(json.loads(Path(a[1]).read_text()), json.loads(Path(a[2]).read_text()), lo, hi))
              or "none, checked")
    elif a and a[0] == "state":
        rows = history()
        if rows:
            print(f"minutes since last update: {minutes_since(rows)}")
        print(json.dumps(state(a[1:]), indent=1))
    elif a and a[0] == "doctor":
        r = doctor()
        for st, name, hint in r:
            print(f"{st:7} {name}" + (f": {hint}" if hint else ""))
        sys.exit(any(x[0] == "MISSING" for x in r))
    elif a and a[0] == "compare" and len(a) == 2:
        r = compare(a[1])
        print("\n".join(r) or "comparable")
        sys.exit(bool(r))
    elif a and a[0] == "lock" and len(a) >= 2:
        lock(a[1:])
        print(f"locked {len(a) - 1} file(s)")
    elif a and a[0] == "verify":
        try:
            r = verify()
        except OSError:
            r = ["(no .delusion/checker.lock: run lock first)"]
        print("\n".join("CHANGED: " + p for p in r) or "checker unchanged")
        sys.exit(bool(r))
    elif a and a[0] == "floor" and len(a) == 2:
        n, bw = int(float(a[1])), bandwidth()
        print(f"floor ~ {floor(n, bw):.3g} s for {n} B at {bw / 1e9:.1f} GB/s (touch each byte once)")
    elif a and a[0] == "degrade" and "--out" in a and len(a) == 4:
        o = a[a.index("--out") + 1]
        Path(o).write_text(degrade(Path(a[1]).read_text(encoding="utf-8")), encoding="utf-8")
        print("wrote", o)
    elif a and a[0] == "archive" and len(a) >= 2:
        print("archived", archive(a[1], a[a.index("--dir") + 1] if "--dir" in a else None).name)
    elif a and a[0] == "history":
        rows = history()
        cols = list(dict.fromkeys(k for r in rows for k in r))
        for r in [dict(zip(cols, cols))] + rows:
            print("  ".join(str(r.get(c, "")) for c in cols))
        if "--html" in a:
            Path(a[a.index("--html") + 1]).write_text(report_html(rows, last_bank()), encoding="utf-8")
    elif a and a[0] == "stop":
        print("STOP: report from the last banked best")
        b = last_bank()
        print(f"bank: {b.name}\n" + (b / "numbers.txt").read_text(encoding="utf-8").strip() if b else "no bank yet")
        print(json.dumps(state([]), indent=1))
    elif a and a[0] == "estimate" and "--tier" in a:
        tier = a[a.index("--tier") + 1]
        print("lens: " + a[a.index("--lens") + 1]) if "--lens" in a else None
        for n, m in estimate(tier):
            print(f"  {n}: ~{m} min")
        print(f"total: ~{sum(m for _, m in estimate(tier))} min")
        if tier != "quick":
            print("judge calls: " + ("12 per pair x 3 pairs = 36 (with runner2)" if tier == "max" else "6 per pair x 3 pairs = 18"))
    else:
        print(__doc__)
