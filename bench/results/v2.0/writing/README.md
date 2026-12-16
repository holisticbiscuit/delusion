# tally

Quick sum / mean / count of the numeric columns in a CSV file. One script (`tally.py`), Python 3.8+, standard library only: nothing to install.

Given `sample.csv`:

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

`count` is the number of non-empty cells, so `price` has 2 (the empty cell is skipped, not treated as 0) and `mean` is sum / count.

## Options

| Option | Effect |
|---|---|
| `--col NAME` | Only this column. Repeat for several. |
| `--delim CHAR` | Field delimiter (default `,`), e.g. `--delim ';'`. |
| `--group-by NAME` | Sum each numeric column per value of `NAME`. |
| `--json` | Print JSON instead of the text table. |

```
$ python tally.py sample.csv --group-by region
rows: 3
north: price=15.5, qty=5
south: qty=1
```

`--group-by` prints sums only (no mean or count). `south` has no `price` because its only price cell is empty.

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

## Which columns are summarised

A column is numeric when every non-empty cell parses as a number. Non-numeric columns (like `region`) are silently left out, as is the `--group-by` column unless you name it with `--col`. A single text cell excludes its whole column.

## Limits and exit codes

- The input must be a file path; `-` (stdin) is not supported.
- Exit codes: `0` ok, `2` file cannot be opened, `3` a column named in `--col` or `--group-by` does not exist (error goes to stderr).
- The file is read as UTF-8 and held in memory.
