"""Published-result loading and consistency checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def load_published_results(repository_root: str | Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    root = Path(repository_root)
    benchmark = pd.read_csv(root / "results/processed/benchmark_summary.csv")
    robustness = pd.read_csv(root / "results/processed/scip_robustness_summary.csv")
    return benchmark, robustness


def assert_benchmark_consistency(benchmark: pd.DataFrame) -> None:
    required = {
        "n_assets",
        "cardinality",
        "solver",
        "status",
        "time_budget_s",
        "solve_time_s",
        "objective",
        "relative_shortfall_vs_gurobi",
    }
    missing = required.difference(benchmark.columns)
    if missing:
        raise ValueError(f"Benchmark summary is missing columns: {sorted(missing)}")
    if benchmark.duplicated(["n_assets", "solver"]).any():
        raise ValueError("Each scale must have one published row per solver.")
    for _, group in benchmark.groupby("n_assets", dropna=False):
        if set(group["solver"]) != {"Gurobi", "MOSEK", "SCIP (SMAC)"}:
            raise ValueError("Each benchmark must include all three solvers.")
        if group["time_budget_s"].nunique() != 1 or group["cardinality"].nunique() != 1:
            raise ValueError("Solvers must use the same time budget and cardinality.")
        if group[list(required)].isna().any().any():
            raise ValueError("Benchmark rows must be complete.")
        numeric = group[
            ["objective", "solve_time_s", "time_budget_s", "relative_shortfall_vs_gurobi"]
        ]
        if not np.isfinite(numeric.to_numpy()).all():
            raise ValueError("Benchmark metrics must be finite.")
        reference = group.loc[group.solver == "Gurobi", "objective"].iloc[0]
        expected = (group.objective - reference).clip(lower=0) / max(abs(reference), 1e-12)
        if not np.allclose(group.relative_shortfall_vs_gurobi, expected, rtol=1e-6, atol=1e-10):
            raise ValueError("Published shortfalls disagree with solver objectives.")
