# tally

**Give it a CSV file, get totals.** `python tally.py sales.csv` prints the sum, mean and count of every numeric column. It is a single script: save `tally.py`, open a terminal in that folder and run it with Python 3.8 or newer. Nothing to install. (On Mac or Linux the command may be `python3` instead of `python`.)

## I want to...

| ...do this | Run |
|---|---|
| summarise every numeric column | `python tally.py sales.csv` |
| summarise only some columns | `python tally.py sales.csv --col price --col qty` |
| get totals per category | `python tally.py sales.csv --group-by region` |
| read a `;`-separated file | `python tally.py sales.csv --delim ';'` |
| read a tab-separated file (bash) | `python tally.py sales.tsv --delim $'\t'` |
| feed the result to another program | `python tally.py sales.csv --json` |

Options can be combined. `python tally.py -h` lists them.

## What you get

For this `sales.csv` (first row is the header):

```
region,price,qty
north,10,2
south,,1
north,5.5,3
```

`python tally.py sales.csv` prints:

```
rows: 3
price: sum=15.5, mean=7.75, count=2
qty: sum=6, mean=2, count=3
```

- `rows` is the number of data rows. `count` is how many non-empty values the column has (a cell with only spaces counts as empty). The empty `price` cell is skipped, not read as 0, so count is 2 and mean is 15.5 / 2.
- `region` is missing because it holds text. Only numeric columns are summarised. The rest are dropped without a warning, even if you ask for them with `--col`.

`python tally.py sales.csv --group-by region` prints sums only (no mean or count), one line per group in the order each group first shows a number. The group column itself is not summarised:

```
rows: 3
north: price=15.5, qty=5
south: qty=1
```

A group appears only if it has at least one number, and a column is omitted for a group that has none of it (`south` has no price). Rows with an empty group cell form a group with an empty name.

`python tally.py sales.csv --json` prints the same data as JSON, with `"columns"` as the key (`"groups"` with `--group-by`):

```json
{
  "rows": 3,
  "columns": {
    "price": {"sum": 15.5, "mean": 7.75, "count": 2},
    "qty": {"sum": 6.0, "mean": 2.0, "count": 3}
  }
}
```

(The real output puts each key on its own line.)

## What counts as a number

A cell is a number if Python's `float()` accepts it: `3`, `-2.5`, `1e3`, also `nan`, `inf` and `1_000`. Spaces around it are ignored. `1,000` and `$5` are not numbers. A column is numeric only if every non-empty cell is a number, so one stray `n/a` removes the whole column from the output. If a column you expect is missing, look for a text cell. If no column is numeric, the output is just `rows: N`. With `nan` or `inf`, `--json` prints `NaN` or `Infinity`, which strict JSON parsers reject.

## Things that surprise people

Most likely first:

- The table shows at most 6 significant digits (`1234567.891` prints as `1.23457e+06`). `--json` keeps full precision.
- A numeric column whose cells are all empty prints `sum=0, mean=None, count=0` (`null` in JSON).
- `--delim` takes exactly one character. In bash, `'\t'` is two characters and crashes with a Python traceback: use `$'\t'`.
- Input must be UTF-8. A UTF-16 file (Excel's "Unicode Text") crashes with a traceback. A byte-order mark (Excel's "CSV UTF-8") sticks to the first column's name, so `--col` or `--group-by` cannot find it.
- `-` for standard input is not supported. The file is read fully into memory.
- Keep every row the same length as the header. A shorter row usually crashes with a traceback; a longer one can crash too, or have its extra cells ignored.
- Name each column once. With `--group-by`, a repeated `--col` doubles that column's sums, and naming the group column in `--col` sums it too.
- A header-only or empty file prints `rows: 0`, but `--col` or `--group-by` on it exits 3, because the header is read from the first data row.
- Group names are exact: `north` and `north ` are different groups.

## Errors and exit codes

Messages start with `tally:` and go to stderr, for example `tally: no column 'nope'`.

| Code | Meaning |
|---|---|
| 0 | success |
| 2 | the file cannot be opened, or the command line is wrong |
| 3 | a name given to `--col` or `--group-by` is not in the header |

Anything else that goes wrong (see above) ends in a Python traceback and exit code 1.
