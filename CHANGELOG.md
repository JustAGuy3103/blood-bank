# Changelog

Newest version first. Each version lists what changed and what does not work.

## Unreleased

### Changed

- The project is pinned to Blood 0.0.30, because that version refuses projects with an older pin. The
  library itself is the same as in 0.1.0.

## 0.1.0 (2026-12-30)

The first release: read bank statements in the formats CAMT, MT940 and MT942.

### Does not work

- Splitting the structured texts of MT940 from other countries than Germany, such as `/EREF/.../REMI/...`. They are
  kept as they are.
- Charges, exchange rates and structured remittance other than the creditor reference. They are not read.
- Joining statements that come in several pages. They stay several statements.
- MT940 texts are not always exact: in rare cases a blank is missing or too many.
- Files larger than the memory. They are read as a whole.
- Building a checkout of this version with Blood 0.0.30, because of its pin. Use the branch `main`. As a dependency
  (`blood pkg add`) the library works with Blood 0.0.28 and 0.0.30.

### Not tried yet

- Files from many banks. Public sample files and random statements were used.
