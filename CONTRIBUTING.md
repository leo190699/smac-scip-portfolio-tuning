# Contributing

Contributions that improve reproducibility, solver diagnostics, or out-of-sample validation are welcome.

1. Create a focused branch and keep generated artifacts reproducible.
2. Run `python scripts/build_results.py` and `pytest`.
3. Do not commit proprietary market data or solver license files.
4. Report solver versions, time limits, seeds, hardware, and whether optimality was proved.
5. Distinguish a best known incumbent from a certified optimum in every table and claim.

For new experiments, preserve raw machine-readable outputs under a new `results/raw` directory and update the build script rather than editing processed tables manually.
