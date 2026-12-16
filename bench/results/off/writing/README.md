# tally

`tally.py` prints quick summaries of the numeric columns of a CSV file: the sum, mean and count of each column, or the sum of each column per group. It is a single Python file that uses only the standard library (Python 3.8 or newer).

## Usage

```
python tally.py [--col COL] [--delim DELIM] [--group-by GROUP_BY] [--json] file
```

The file must be UTF-8 and have a header row. Examples below use this `sample.csv`:

```
region,price,qty
north,10,2
south,,1
north,5.5,3
```

### Summarise every numeric column

```
$ python tally.py sample.csv
rows: 3
price: sum=15.5, mean=7.75, count=2
qty: sum=6, mean=2, count=3
```

`rows` is the number of data rows. `count` is how many non-empty numeric cells the column has, and the mean is the sum divided by that count. The `region` column is left out because it is not numeric.

### Options

| Option | Effect |
|---|---|
| `--col NAME` | Only summarise this column. Repeat the option for several columns. |
| `--delim CHAR` | Field delimiter. Default `,`. For tab-separated files, use `--delim $'\t'` in bash. |
| `--group-by NAME` | Instead of sum/mean/count, print the **sum** of each numeric column for each distinct value of `NAME`. The group column itself is not summarised. |
| `--json` | Print JSON instead of the text table. |
| `-h`, `--help` | Show the built-in help. |

Grouping example:

```
$ python tally.py sample.csv --group-by region
rows: 3
north: price=15.5, qty=5
south: qty=1
```

A group has no entry for a column when all of that group's cells in the column are empty (`south` has no `price`). Groups are listed in the order they first appear in the file.

JSON output has `"rows"` plus either `"columns"` (name -> `sum`, `mean`, `count`) or, with `--group-by`, `"groups"` (value -> name -> sum). In JSON, sums and means are always floats (`6.0`).

## How columns are treated

- A column counts as numeric when every non-empty cell parses as a number (Python `float`, so `1e3`, `nan` and `inf` are accepted). Empty or whitespace-only cells are skipped.
- Columns that are not numeric are silently left out, including ones you name with `--col`. If nothing numeric is left, only the `rows:` line is printed.
- A numeric column with no values at all shows `sum=0`, `count=0` and `mean=None` (`null` in JSON).
- In the text table, sums and means are printed with up to 6 significant digits (`%g`). Use `--json` for full precision.
- Only the first line of the file is the header, and a file with no data rows reports `rows: 0`.

## Errors

Errors go to stderr, with no output on stdout.

| Exit code | Meaning |
|---|---|
| 0 | Success |
| 2 | The file could not be opened (`tally: [Errno 2] No such file or directory: ...`) |
| 3 | A column given to `--col` or `--group-by` is not in the header (`tally: no column 'zz'`) |

Not handled: a row with fewer fields than the header makes the tool crash with a Python traceback, and a UTF-8 byte-order mark ends up in the first column's name.
