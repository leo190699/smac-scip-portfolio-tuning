# Contributing

Contributions that improve reproducibility, solver diagnostics, or out-of-sample validation are welcome.

1. Create a focused branch and keep generated artifacts reproducible.
2. Run `make results` and `make test`. Install `.[test,tuning]` for the live solver test.
3. Do not commit proprietary market data or solver license files.
4. Report solver versions, time limits, seeds, hardware, and whether optimality was proved.
5. Distinguish a best known incumbent from a certified optimum in every table and claim.

For new experiments, preserve raw machine-readable outputs under a new `results/raw` directory and document how to derive any new tables from those outputs.
