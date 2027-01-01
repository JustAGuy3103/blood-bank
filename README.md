# blood-bank

[![Tests](https://github.com/JustAGuy3103/blood-bank/actions/workflows/test.yml/badge.svg)](https://github.com/JustAGuy3103/blood-bank/actions/workflows/test.yml)

Read bank statements in [Blood](https://github.com/anomalyco/blood), for example for your bookkeeping:
the files that a bank offers for download, not the bank account itself.

- CAMT (`camt.052`, `camt.053`, `camt.054`, all versions) and the older MT940 and MT942
- One simple list of payments for all formats, with name, account, text, references and exact amounts
- Splits bookings that hold several payments, if the bank gives the single amounts
- Checks that opening balance, bookings and closing balance fit together, and warns about everything
  it cannot read
- Writes CSV for spreadsheets, and JSON
- The library is pure: it cannot touch files or the network

## Command line

```sh
mkdir -p build && blood build bank_cli.main -o build/bank
```

```sh
build/bank show statement.xml
build/bank convert january.zip february.sta --output payments.csv
build/bank convert january.zip --output payments.csv --decimal-comma --force
```

ZIP files with several statements can be used directly. `--decimal-comma` writes `12,50` and semicolons,
as spreadsheets in many countries expect it. Existing files are only replaced with `--force`. The exit code
is 1 when there are warnings, so scripts can notice them.

## Library

```sh
blood pkg add github:JustAGuy3103/blood-bank --name bank --tag v0.1.0 --path lib
```

```blood
namespace app

pub fn main() needs { std.sys.Fs, std.sys.Stdio } {
    try {
        let file = bank.read(std.sys.Fs.read("statement.xml")?)?
        for w in file.warnings { std.sys.Stdio.eprintln("${w.place}: ${w.message}") }
        for s in file.statements {
            for e in s.entries { std.sys.Stdio.write_out("${bank.amount_text(e.amount)} ${e.currency}  ${e.name}: ${e.text}\n")? }
        }
    } catch {
        bank.ReadError { message } => std.sys.Stdio.eprintln(message),
        std.sys.IoError { path, .. } => std.sys.Stdio.eprintln("cannot use $path"),
    }
}
```

`Entry` in [lib/model.blood](lib/model.blood) describes all fields. Amounts are `decimal.Decimal` from Blood's
official `decimal` package, below zero when money leaves the account.

## Good to know

- Intraday reports and notifications hold bookings that come again in a statement. Do not add them up.
  The column `Kind` tells them apart.
- MT940 cuts long texts into short pieces and often loses the blanks between them. They are put back
  where a piece is shorter than it could be. In rare cases a blank is still missing or too many.

## Limits

- The structured texts of MT940 are read as German banks write them (`?20SVWZ+...`). Texts of other
  countries, such as `/EREF/.../REMI/...`, are kept as they are.
- Charges, exchange rates and structured remittance other than the creditor reference are not read.
- Statements that come in several pages stay several statements.
- Files are read into memory as a whole: about 20 MB per second.
- Tested with public sample files and random statements, not yet with files from many banks. Please open an
  issue with an invented example if a file of your bank is not read well. Never post real statements.

## Changing it

| Change | File |
| --- | --- |
| Another field | `lib/model.blood`, `lib/camt.blood`, `lib/mt940.blood` and `lib/table.blood` |
| Where something is found in CAMT | `lib/camt.blood` |
| Fields and keywords of MT940 | `describe` and `KEYWORDS` in `lib/mt940.blood` |
| Another file format | `read` in `lib/read.blood` |
| Columns of the table | `cells` in `lib/table.blood` |
| Options and output formats of the program | `cli/main.blood` |
| A new version | `version` in both `package.blood` files and in `cli/main.blood`, `--tag` in this file, and an entry in `CHANGELOG.md` |
| Blood version | `toolchain` in `workspace.blood` |

## Tests

```sh
blood check && blood lint && blood test
scripts/test-cli.py build/bank
```

The script writes random statements as CAMT version 02 and 08 and as MT940, and compares every payment.

## Changes

[CHANGELOG.md](CHANGELOG.md) lists what changed in each version and what does not work.

## License

MIT, see [LICENSE](LICENSE).
