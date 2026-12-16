"""Flag numbers in a final report that no command output contains (an estimate passed off as a measurement).

Usage: python check_report.py report.txt log1.txt [log2.txt ...]
Checks every number with a unit (x, %, s, ms, us, µs, ns, MB, KB, GB) or with 3+ digits. Commas are ignored.
Exit 1 and list the numbers that appear in no log.
"""
import re, sys

NUM = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)\s*(x|%|s|ms|us|µs|ns|MB|KB|GB)?(?![\w])")


def numbers(text):
    out = []
    for m in NUM.finditer(text):
        n = m.group(1).replace(",", "").rstrip(".")
        if m.group(2) or len(n.split(".")[0]) >= 3:
            out.append(n)
    return out


def unbacked(report, logs):
    seen = set(numbers(logs)) | set(re.findall(r"\d+(?:\.\d+)?", logs.replace(",", "")))
    return sorted({n for n in numbers(report) if n not in seen})


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        logs = "fast 1.25 ms (1.20-1.31)  speedup 1,234x  median 6,577,941x"
        assert unbacked("1.25 ms, 1,234x faster, 6,577,941x", logs) == []
        assert unbacked("1.25 ms and 999,999x", logs) == ["999999"], unbacked("1.25 ms and 999,999x", logs)
        print("selftest ok")
        sys.exit(0)
    rep = open(sys.argv[1], encoding="utf-8").read()
    logs = "\n".join(open(p, encoding="utf-8", errors="replace").read() for p in sys.argv[2:])
    bad = unbacked(rep, logs)
    for n in bad:
        print(f"UNBACKED: {n} appears in the report but in no log")
    print(f"{len(bad)} unbacked number(s)")
    sys.exit(1 if bad else 0)
