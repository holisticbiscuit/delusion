"""tally: quick numeric summaries of a CSV file."""
import argparse, csv, json, sys
from collections import defaultdict


def number(s):
    try:
        return float(s)
    except ValueError:
        return None


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tally", description="Summarise the numeric columns of a CSV file.")
    ap.add_argument("file")
    ap.add_argument("--col", action="append", help="only this column (repeatable)")
    ap.add_argument("--delim", default=",", help="field delimiter (default ,)")
    ap.add_argument("--group-by", help="sum each numeric column per value of this column")
    ap.add_argument("--json", action="store_true", help="print JSON instead of a table")
    a = ap.parse_args(argv)
    try:
        f = open(a.file, newline="", encoding="utf-8")
    except OSError as e:
        print(f"tally: {e}", file=sys.stderr)
        return 2
    with f:
        rows = list(csv.DictReader(f, delimiter=a.delim))
    header = list(rows[0].keys()) if rows else []
    for c in (a.col or []) + ([a.group_by] if a.group_by else []):
        if c not in header:
            print(f"tally: no column {c!r}", file=sys.stderr)
            return 3
    cols = a.col or [c for c in header if c != a.group_by]
    # a column is numeric when every non-empty cell parses as a number; empty cells are skipped
    numeric = [c for c in cols if all((v := r[c].strip()) == "" or number(v) is not None for r in rows)]
    if a.group_by:
        out = defaultdict(lambda: defaultdict(float))
        for r in rows:
            for c in numeric:
                if r[c].strip():
                    out[r[a.group_by]][c] += float(r[c])
        result = {"rows": len(rows), "groups": {g: dict(v) for g, v in out.items()}}
    else:
        stats = {}
        for c in numeric:
            vals = [float(r[c]) for r in rows if r[c].strip()]
            stats[c] = {"sum": sum(vals), "mean": sum(vals) / len(vals) if vals else None, "count": len(vals)}
        result = {"rows": len(rows), "columns": stats}
    if a.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"rows: {result['rows']}")
        for k, v in result.get("columns", result.get("groups", {})).items():
            print(f"{k}: " + ", ".join(f"{kk}={vv:g}" if isinstance(vv, float) else f"{kk}={vv}" for kk, vv in v.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
