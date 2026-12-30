This is a Blood workspace: `lib` (package `bank`) and `cli` (package `bank_cli`).

- Everything is in English: code, comments, messages and docs.
- Run `blood guide` for syntax and `blood guide std` for the standard library.
- Run `blood check`, `blood lint`, `blood test` and `scripts/test-cli.py build/bank` after edits.
- "Changing it" in `README.md` says which file to edit for which change.
- Never drop a booking silently: what cannot be read becomes a warning with its place.
- Amounts are exact decimals. Never use floating point numbers for money.
- The library stays pure (`caps: []`), and no input may make it trap.
- Use invented statements in tests, never real ones.
