"""Published-result loading and consistency checks."""

from __future__ import annotations

from pathlib import Path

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
    if (benchmark["relative_shortfall_vs_gurobi"].dropna() < -1e-12).any():
        raise ValueError("Published shortfalls must be non-negative.")
