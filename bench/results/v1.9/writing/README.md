# tally

Quick numeric summaries of a CSV file. `tally.py` is one file, Python 3.8+, standard library only: nothing to install.

```
python tally.py FILE [--col NAME]... [--delim CHAR] [--group-by NAME] [--json]
```

## Example

`sample.csv`:

```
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

`region` is text, so it is left out. The empty `price` cell is skipped, so `price` has `count=2` and the mean is over 2 values.

Sum per group with `--group-by`:

```
$ python tally.py sample.csv --group-by region
rows: 3
north: price=15.5, qty=5
south: qty=1
```

JSON output with `--json` (shown for one column):

```
$ python tally.py sample.csv --col price --json
{
  "rows": 3,
  "columns": {
    "price": {
      "sum": 15.5,
      "mean": 7.75,
      "count": 2
    }
  }
}
```

## Options

| Option | What it does |
|---|---|
| `FILE` | CSV file to read. Required. UTF-8. The first line must be the header. |
| `--col NAME` | Only summarise this column. Repeat it for several. Columns print in the order given. |
| `--delim CHAR` | Field delimiter, one character. Default `,`. For tabs in bash use `--delim $'\t'`; the text `'\t'` is rejected. |
| `--group-by NAME` | Sum each numeric column per value of `NAME` instead of the overall summary. |
| `--json` | Print JSON instead of text. |

## What it computes

- **A column counts as numeric** if every non-empty cell parses as a number (`10`, `5.5`, `1e3`; Python `float` rules). One bad cell such as `n/a` makes the whole column non-numeric.
- **Non-numeric columns are dropped silently**, even if you name them with `--col`. You then get only the `rows:` line.
- **Empty cells are skipped.** Cells holding only spaces count as empty.
- **Default output**, per numeric column: `sum`, `mean`, `count` (non-empty cells). A column with no values at all shows `count=0` and `mean=None` (`null` in JSON).
- **`rows`** is the number of data rows, header excluded.
- **`--group-by`** gives sums only (no mean or count). The group column is not summarised unless you also list it with `--col`. A group appears under a column only if it has at least one value there (`south` has no `price` above). Group names come out as written in the file.
- **Number format in text output**: floats print with up to 6 significant digits (`%g`), so `1234567.5` prints as `1.23457e+06`. Counts are exact. JSON gives full precision.
- `nan` and `inf` cells parse as numbers, so they are not skipped and they poison the sum and mean.

## Exit codes and errors

| Code | Meaning |
|---|---|
| 0 | Success |
| 2 | File could not be opened. Message: `tally: [Errno 2] No such file or directory: ...` |
| 3 | A `--col` or `--group-by` name is not in the header. Message: `tally: no column 'nope'` |

An empty file or a header-only file prints `rows: 0`.

## Limits

- Not handled: a row with fewer fields than the header makes `tally.py` crash with a Python traceback (`AttributeError`). Fix the row first.
- A UTF-8 file with a byte order mark gets a first column named `\ufeff...` (the BOM is not stripped), so `--col` will not match it by its plain name.
- The whole file is read into memory.
- Only `sum`, `mean`, `count`. No median, min, max, or filtering.
