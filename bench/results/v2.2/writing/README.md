# tally

Summarise the numeric columns of a CSV file from the command line.

```
python tally.py data.csv
```

## Quick start

Given `sample.csv`:

```csv
region,price,qty
north,10,2
south,,1
north,5.5,3
```

```
$ python tally.py sample.csv
rows: 3
price: sum=15.5, mean=7.75, count=2
qty: sum=6, mean=2, count=3
```

tally auto-detects numeric columns. A column is numeric when every non-empty
cell parses as a number. Empty cells are skipped — `price` above has count=2
because one row is blank. A single non-numeric cell such as `N/A` causes the
entire column to be silently excluded.

## Options

| Option | Description |
|---|---|
| `--col COL` | Only summarise this column. Repeatable: `--col price --col qty`. |
| `--group-by COL` | Sum each numeric column per distinct value of COL. |
| `--delim CHAR` | Field delimiter (default: `,`). |
| `--json` | Output JSON instead of the default plain-text format. |

## Examples

### Filter to one column

```
$ python tally.py sample.csv --col price
rows: 3
price: sum=15.5, mean=7.75, count=2
```

### Group by a column

```
$ python tally.py sample.csv --group-by region
rows: 3
north: price=15.5, qty=5
south: qty=1
```

Group-by mode reports only the **sum** per numeric column per group (no mean or
count). A column with no values in a group is omitted from that group's line
— south has no price. A group where every selected column is empty does not
appear at all.

### Combine --group-by and --col

```
$ python tally.py sample.csv --group-by region --col price
rows: 3
north: price=15.5
```

### JSON output

```
$ python tally.py sample.csv --json
{
  "rows": 3,
  "columns": {
    "price": {
      "sum": 15.5,
      "mean": 7.75,
      "count": 2
    },
    "qty": {
      "sum": 6.0,
      "mean": 2.0,
      "count": 3
    }
  }
}
```

With `--group-by`, the JSON key is `"groups"` instead of `"columns"`:

```
$ python tally.py sample.csv --group-by region --json
{
  "rows": 3,
  "groups": {
    "north": {
      "price": 15.5,
      "qty": 5.0
    },
    "south": {
      "qty": 1.0
    }
  }
}
```

## Number formatting

Plain-text output uses Python's `:g` format (6 significant digits, scientific
notation for large values). JSON output preserves full float precision.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `2` | Missing argument, or file not found |
| `3` | A `--col` or `--group-by` name does not exist in the CSV header |

## Requirements

- Python 3.8+ (uses the walrus operator `:=`).
- No external dependencies — standard library only (`argparse`, `csv`, `json`,
  `sys`, `collections`).
- Input files must be UTF-8 encoded.
