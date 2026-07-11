#!/usr/bin/env python3
"""Fail fast when publication tables drift from frozen experiment artifacts."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import nbformat
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]


def verify_json() -> None:
    for path in (ROOT / "results/raw").rglob("*.json"):
        json.loads(path.read_text())


def verify_large_benchmarks() -> None:
    processed = pd.read_csv(ROOT / "results/processed/benchmark_summary.csv")
    for folder, n_assets in [("n50_k10", 50), ("n100_k15", 100), ("n250_k20", 250)]:
        raw = pd.read_csv(ROOT / "results/raw" / folder / "equal_budget_benchmark.csv")
        published = processed[processed.n_assets == n_assets].set_index("solver")
        labels = {
            "Gurobi equal budget": "Gurobi",
            "Mosek equal budget": "MOSEK",
            "SCIP champion (median seed)": "SCIP (SMAC)",
        }
        for row in raw.itertuples():
            label = labels[row.solver]
            assert np.isclose(published.loc[label, "objective"], row.objective_xQx_plus_qx)
            assert np.isclose(published.loc[label, "solve_time_s"], row.solve_time_s)


def verify_champions() -> None:
    frame = pd.read_csv(ROOT / "results/processed/scip_robustness_summary.csv")
    assert frame.n_assets.tolist() == [50, 100, 250]
    assert frame.source_trial.tolist() == [27, 23, 14]
    assert frame.feasible_rate.eq(1.0).all()
    targeted = pd.read_csv(ROOT / "results/processed/n250_targeted_rescore_summary.csv")
    assert targeted.source_trial.tolist() == [3, 2, 22]
    assert targeted.mean_relative_shortfall.min() > frame.loc[frame.n_assets == 250, "mean_relative_shortfall"].iloc[0]


def verify_notebook() -> None:
    path = ROOT / "notebooks/scip_smac_portfolio_tuning.ipynb"
    notebook = nbformat.read(path, as_version=4)
    code_cells = [cell.source for cell in notebook.cells if cell.cell_type == "code"]
    for index, source in enumerate(code_cells, 1):
        ast.parse(source, filename=f"notebook-cell-{index}")
    source = "\n".join(code_cells)
    assert "RUN_SMAC_TUNING = False" in source
    assert "/Users/" not in source


def main() -> None:
    verify_json()
    verify_large_benchmarks()
    verify_champions()
    verify_notebook()
    print("Publication artifacts are internally consistent.")


if __name__ == "__main__":
    main()
