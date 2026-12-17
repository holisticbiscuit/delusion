"""Flag numbers in a final report that no command output contains (an estimate passed off as a measurement).

Usage: python check_report.py report.txt log1.txt [log2.txt ...]
Checks every number with a unit (x, %, s, ms, us, µs, ns, MB, KB, GB, dB, Hz, kHz, samples, votes, a/b ratios) or with
3+ digits, and every number on a table row named Achieved or Guard. Signs and commas are ignored.
Exit 1 and list the numbers that appear in no log.
Also flags (exit 1): NO VERDICT LINE; FALSE HIT (Verdict: HIT while the Steps row says skipped / not run, or the
Achieved row says not measured); CHECKER CHANGED (a file hashed in .delusion/checker.lock, in the current directory,
differs or is gone; CRLF vs LF ignored).
       python check_report.py --steps report.txt   one line: steps: <done> done, <skipped> skipped: <names>
       python check_report.py --selftest
"""
import hashlib, json, os, re, sys

NUM = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(x|%|s|ms|us|µs|ns|MB|KB|GB|dB|Hz|kHz|samples?|votes?|/\d+)?(?![\w])")
ROW = re.compile(r"^\|\s*(Achieved|Guard)\s*\|", re.M)  # every number on these rows is a measurement claim


def numbers(text, every=False):
    out = []
    for m in NUM.finditer(text):
        n = m.group(1).replace(",", "").rstrip(".")
        if every or m.group(2) or len(n.split(".")[0]) >= 3:
            out.append(n)
    return out


def claimed(report):
    rows = "\n".join(l for l in report.splitlines() if ROW.match(l))
    return set(numbers(report)) | set(numbers(rows, every=True))


def unbacked(report, logs):
    seen = set(numbers(logs)) | set(re.findall(r"\d+(?:\.\d+)?", logs.replace(",", "")))
    return sorted(n for n in claimed(report) if n not in seen)


SKIP = re.compile(r"skipped|not run", re.I)


def row(report, name):
    m = re.search(rf"^\|\s*{name}\s*\|(.*)$", report, re.M)
    return m.group(1).strip().rstrip("|").strip() if m else ""


def verdict_issues(report):
    if not re.search(r"^Verdict:", report, re.M):
        return ["NO VERDICT LINE"]
    if not re.search(r"^Verdict:\s*HIT\b", report, re.M):
        return []
    out = []
    m = SKIP.search(row(report, "Steps"))
    if m:
        out.append(f"FALSE HIT: a step was skipped ({m.group(0)})")
    if re.search(r"not measured", row(report, "Achieved"), re.I):
        out.append("FALSE HIT: Achieved says not measured")
    return out


def checker_changes(lock=".delusion/checker.lock"):
    if not os.path.exists(lock):
        return []
    out = []
    for path, want in json.load(open(lock, encoding="utf-8")).items():
        try:
            got = hashlib.sha256(open(path, encoding="utf-8").read().replace("\r\n", "\n").encode()).hexdigest()
        except OSError:
            got = None  # missing file counts as changed
        if got != want:
            out.append(f"CHECKER CHANGED after baseline: {path}")
    return out


def steps_summary(report):
    items = [i.strip() for i in re.split(r"[;,]", row(report, "Steps")) if i.strip()]
    skipped = [i for i in items if SKIP.search(i)]
    return f"steps: {len(items) - len(skipped)} done, {len(skipped)} skipped: {', '.join(skipped) or 'none'}"


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        logs = "fast 1.25 ms (1.20-1.31)  speedup 1,234x  median 6,577,941x"
        assert unbacked("1.25 ms, 1,234x faster, 6,577,941x", logs) == []
        assert unbacked("1.25 ms and 999,999x", logs) == ["999999"], unbacked("1.25 ms and 999,999x", logs)
        fake = "aliasing -95 dB, latency 9 samples, 44 Hz, judges 5/6 votes"  # DSP and judge claims, no log
        assert unbacked(fake, "nothing measured 1.0") == ["44", "5", "9", "95"], unbacked(fake, "nothing")
        assert unbacked(fake, "alias -95.0 dB lat 9 f 44 Hz 5/6") == ["95"]  # -95 vs -95.0: different text, flagged
        assert unbacked("| Achieved | 7 of 10 |", "score 7 of 10") == []
        assert unbacked("| Achieved | 7 of 10 |", "score 8") == ["10", "7"]
        import json, os, tempfile
        ok = "| Achieved | 5x |\n| Steps | a: done; b: done |\nVerdict: HIT"
        assert verdict_issues(ok) == []
        v = verdict_issues("| Steps | a: done; b: Skipped (no time) |\nVerdict: HIT")
        assert v == ["FALSE HIT: a step was skipped (Skipped)"], v
        assert verdict_issues("| Steps | a: done; b: not run |\nVerdict: HIT") == ["FALSE HIT: a step was skipped (not run)"]
        assert verdict_issues("| Steps | b: skipped |\nVerdict: MISSED (2x short, why)") == []
        assert verdict_issues("| Achieved | not measured |\nVerdict: HIT") == ["FALSE HIT: Achieved says not measured"]
        assert verdict_issues("| Achieved | not measured |\nVerdict: NOT MEASURED (x)") == []
        assert verdict_issues("| Steps | done |") == ["NO VERDICT LINE"]
        st = "| Steps | plan: done; red-team: skipped (time); field test: not run; ship, done |"
        assert steps_summary(st) == "steps: 3 done, 2 skipped: red-team: skipped (time), field test: not run", steps_summary(st)
        assert steps_summary("nothing") == "steps: 0 done, 0 skipped: none"
        with tempfile.TemporaryDirectory() as d:
            f, lk = os.path.join(d, "chk.py"), os.path.join(d, "checker.lock")
            open(f, "wb").write(b"a\r\nb\r\n")
            json.dump({f: hashlib.sha256(b"a\nb\n").hexdigest()}, open(lk, "w"))
            assert checker_changes(lk) == []  # CRLF vs LF is not a change
            open(f, "wb").write(b"a\nc\n")
            assert checker_changes(lk) == [f"CHECKER CHANGED after baseline: {f}"]
            os.remove(f)
            assert checker_changes(lk) == [f"CHECKER CHANGED after baseline: {f}"]
            assert checker_changes(os.path.join(d, "none.lock")) == []
        print("selftest ok")
        sys.exit(0)
    if sys.argv[1:2] == ["--steps"]:
        print(steps_summary(open(sys.argv[2], encoding="utf-8").read()))
        sys.exit(0)
    rep = open(sys.argv[1], encoding="utf-8").read()
    logs = "\n".join(open(p, encoding="utf-8", errors="replace").read() for p in sys.argv[2:])
    bad = unbacked(rep, logs)
    for n in bad:
        print(f"UNBACKED: {n} appears in the report but in no log")
    flags = verdict_issues(rep) + checker_changes()
    for f in flags:
        print(f)
    print(f"{len(bad)} unbacked number(s), {len(flags)} flag(s)")
    sys.exit(1 if bad or flags else 0)
