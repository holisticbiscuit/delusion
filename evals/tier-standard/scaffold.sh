#!/usr/bin/env bash
# a module with a few callers, nothing published: standard tier
mkdir -p app
cat > app/export.py <<'PY'
def to_csv(rows):
    out = ""
    for r in rows:
        out = out + ",".join(str(v) for v in r) + "\n"
    return out
PY
cat > app/reports.py <<'PY'
from app.export import to_csv


def sales_report(rows):
    return to_csv([("id", "total")] + rows)
PY
cat > app/cli.py <<'PY'
from app.reports import sales_report

if __name__ == "__main__":
    print(sales_report([(1, 2.5), (2, 3.0)]))
PY
