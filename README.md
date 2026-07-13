# SMAC3-Tuned SCIP for Cardinality-Constrained Index Tracking

[![Paper](https://img.shields.io/badge/paper-LaTeX-087E8B)](paper/main.tex)
[![License: MIT](https://img.shields.io/badge/license-MIT-30343B.svg)](LICENSE)

This repository studies automated SCIP configuration for a convex mixed-integer quadratic index-tracking problem. SMAC3 tunes 17 branching, heuristic, presolving, separation, numerical, and node-selection parameters. The selected configurations are then compared with Gurobi and MOSEK under matched solver budgets.

The main result is deliberately narrow: **Gurobi finds the best incumbent, while SMAC-tuned SCIP consistently produces a closer feasible incumbent than MOSEK at the three larger scales.** The larger instances are not solved to proven global optimality.

![Equal-budget solution quality](figures/equal_budget_shortfall.png)

## Results

| Assets | K | Budget | Gurobi | Tuned SCIP | MOSEK | SCIP shortfall | MOSEK shortfall |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30 | 5 | 120 s | -0.0004535318 | -0.0004535310 | -0.0004535317 | 0.0002% | 0.0000% |
| 50 | 10 | 180 s | -0.0004948324 | -0.0004940051 | -0.0004936739 | 0.1672% | 0.2341% |
| 100 | 15 | 300 s | -0.0005090585 | -0.0005072658 | -0.0005041606 | 0.3522% | 0.9621% |
| 250 | 20 | 600 s | -0.0005149471 | -0.0005123952 | -0.0005100729 | 0.4956% | 0.9465% |

At `n=30`, all solvers report optimality; SCIP matches the objective numerically but is slower. At `n>=50`, the Gurobi row is the best known feasible incumbent at the time limit, not a proven optimum. The full precision values and native diagnostics are in [`benchmark_summary.csv`](results/processed/benchmark_summary.csv).

Three-seed validation of the retained SCIP champions gives mean shortfalls of 0.199%, 0.393%, and 0.464% at `n=50`, `n=100`, and `n=250`. All validation runs satisfy the model constraints.

## Model

For asset returns `R` and benchmark returns `r_b`, the constant-free tracking-error objective is

```text
minimize    x' Q x + q' x
subject to  sum(x) = 1
            0 <= x_i <= y_i
            sum(y) = K
            y_i in {0, 1}
```

where `Q = Cov(R)` and `q = -2 Cov(R, r_b)`. Since `Q` is positive semidefinite, this is a convex MIQP. The full derivation, algorithm-configuration protocol, and limitations are in [`paper/main.tex`](paper/main.tex).

## Repository Map

| Path | Purpose |
|---|---|
| [`notebooks/scip_smac_portfolio_tuning.ipynb`](notebooks/scip_smac_portfolio_tuning.ipynb) | Final English notebook and executable study |
| [`src/investsuite_smac`](src/investsuite_smac) | Reusable data, model, tuning, and validation code |
| [`results/raw`](results/raw) | Frozen CSV/JSON artifacts from the completed runs |
| [`results/processed`](results/processed) | Consolidated publication tables and champion configurations |
| [`figures`](figures) | Reproducible PNG and PDF figures |
| [`paper`](paper) | XeLaTeX manuscript, bibliography, and automated PDF build |
| [`tests`](tests) | Fast tests that do not require commercial solver licenses |

## Quick Start

Create the environment:

```bash
conda env create -f environment.yml
conda activate smac-scip-portfolio
pip install -e .
```

Regenerate the published tables and figures without solving any MIQPs:

```bash
python scripts/build_results.py
pytest
```

Open the notebook:

```bash
jupyter lab notebooks/scip_smac_portfolio_tuning.ipynb
```

The notebook defaults to `RUN_SMAC_TUNING = False` and `RUN_MULTI_SEED_VALIDATION = False`. Change these only when the required solvers and licenses are available.

## Data

The study used `SP500.xlsx`, with sheets named `AssetPrices` and `IndexPrices`, 783 weekly price observations from 2009-01-01 through 2023-12-28, and 428 asset columns. The workbook is intentionally not redistributed. Place an authorized copy at `data/SP500.xlsx`; see [`data/README.md`](data/README.md) for the schema.

## Experimental Protocol

1. Build one quadratic MIQP from the first `n` asset columns.
2. Obtain a commercial reference incumbent under a fixed limit.
3. Tune SCIP sequentially with SMAC3 using shorter fixed-budget trials.
4. Retain several quality-ranked configurations.
5. Re-run finalists with seeds 0, 1, and 2 under the final solver budget.
6. Compare Gurobi, MOSEK, and the median-seed SCIP champion under that budget.

The target ranks feasible incumbents primarily by relative objective shortfall and uses solve time only as a tie-breaker. Invalid or over-budget trials receive a crash cost.

## Important Limitations

- Larger-scale objectives are measured against the best known Gurobi incumbent, not the unknown global optimum.
- Native SCIP and MOSEK gaps were not exposed by the CVXPY bridge in these runs; only Gurobi gap and bound diagnostics are available.
- The `n=250` tuning campaign scored only 4 of 25 trials because an early accounting rule was too strict around the 120-second limit. The final three-seed validation remains usable. A targeted re-score of trials 2, 3, and 22 did not beat global champion trial 14.
- This is a single-workbook study. Generalization across time windows, asset orderings, and universes remains future work.
- The publication scope is the quadratic MIQP only; earlier norm-form experiments are excluded.

## Citation

Use [`CITATION.cff`](CITATION.cff). Add the public repository URL and release DOI after the GitHub repository and archival release exist.

## License

Code and original documentation are released under the [MIT License](LICENSE). Solver software, commercial licenses, and the input workbook remain subject to their own terms.
