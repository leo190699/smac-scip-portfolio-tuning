#!/usr/bin/env python3
"""Normalize the frozen experiments and regenerate all publication figures."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "results" / "raw"
PROCESSED = ROOT / "results" / "processed"
FIGURES = ROOT / "figures"
COLORS = {"Gurobi": "#30343B", "MOSEK": "#D98C10", "SCIP (SMAC)": "#087E8B"}


def _shortfall(objective: float, reference: float) -> float:
    return max(0.0, objective - reference) / max(abs(reference), 1e-12)


def _read_n30() -> pd.DataFrame:
    payload = json.loads((RAW / "n30_k5/equal_budget_benchmark.json").read_text())
    frame = pd.DataFrame(payload["rows"])
    frame["n_assets"] = 30
    frame["cardinality"] = 5
    frame["time_budget_s"] = payload["time_budget_s"]
    frame["reference_kind"] = payload["reference_kind"]
    return frame


def _read_large_scale(folder: str, n_assets: int, cardinality: int, budget: float) -> pd.DataFrame:
    frame = pd.read_csv(RAW / folder / "equal_budget_benchmark.csv")
    frame = frame.rename(columns={"objective_xQx_plus_qx": "objective"})
    frame["solver"] = frame["solver"].replace(
        {
            "Gurobi equal budget": "Gurobi",
            "Mosek equal budget": "MOSEK",
            "SCIP champion (median seed)": "SCIP (SMAC)",
        }
    )
    frame["n_assets"] = n_assets
    frame["cardinality"] = cardinality
    frame["time_budget_s"] = budget
    frame["reference_kind"] = "best_known_gurobi_incumbent"
    return frame


def build_benchmark_summary() -> pd.DataFrame:
    frames = [
        _read_n30(),
        _read_large_scale("n50_k10", 50, 10, 180.0),
        _read_large_scale("n100_k15", 100, 15, 300.0),
        _read_large_scale("n250_k20", 250, 20, 600.0),
    ]
    benchmark = pd.concat(frames, ignore_index=True, sort=False)
    benchmark["relative_shortfall_vs_gurobi"] = np.nan
    for n_assets, group in benchmark.groupby("n_assets"):
        reference = float(group.loc[group["solver"] == "Gurobi", "objective"].iloc[0])
        benchmark.loc[group.index, "relative_shortfall_vs_gurobi"] = group["objective"].map(
            lambda value: _shortfall(float(value), reference)
        )
    preferred = [
        "n_assets",
        "cardinality",
        "solver",
        "status",
        "reference_kind",
        "time_budget_s",
        "solve_time_s",
        "objective",
        "relative_shortfall_vs_gurobi",
        "best_bound_native",
        "mip_gap_native",
        "node_count",
        "active_assets",
        "constraints_ok",
        "expected_return",
        "portfolio_variance",
    ]
    benchmark = benchmark[[column for column in preferred if column in benchmark.columns]]
    benchmark.to_csv(PROCESSED / "benchmark_summary.csv", index=False)
    return benchmark


def build_robustness_summary() -> pd.DataFrame:
    frames = []
    for folder, n_assets, cardinality in [
        ("n50_k10", 50, 10),
        ("n100_k15", 100, 15),
        ("n250_k20", 250, 20),
    ]:
        frame = pd.read_csv(RAW / folder / "scip_finalist_summary.csv")
        # The CSV is ordered by the robust aggregate score. Its `rank` column
        # preserves the finalist's original SMAC rank and is not the validation order.
        champion = frame.iloc[0].copy()
        champion["n_assets"] = n_assets
        champion["cardinality"] = cardinality
        frames.append(champion)
    robustness = pd.DataFrame(frames)
    columns = [
        "n_assets",
        "cardinality",
        "source_trial",
        "runs",
        "feasible_rate",
        "optimal_rate",
        "mean_time_s",
        "best_objective",
        "mean_objective",
        "worst_objective",
        "mean_relative_shortfall",
        "worst_relative_shortfall",
        "params",
    ]
    robustness = robustness[columns]
    robustness.to_csv(PROCESSED / "scip_robustness_summary.csv", index=False)
    champion_configs = {
        str(int(row.n_assets)): {
            "cardinality": int(row.cardinality),
            "source_trial": int(row.source_trial),
            "parameters": json.loads(row.params),
        }
        for row in robustness.itertuples()
    }
    (PROCESSED / "champion_configurations.json").write_text(
        json.dumps(champion_configs, indent=2) + "\n"
    )
    return robustness


def build_rescore_summary() -> pd.DataFrame:
    frame = pd.read_csv(RAW / "n250_k20/rescore_trials_2_3_22/quality_rescore_summary.csv")
    frame["interpretation"] = "targeted_subset_only"
    frame.to_csv(PROCESSED / "n250_targeted_rescore_summary.csv", index=False)
    return frame


def _style() -> None:
    plt.rcParams.update(
        {
            "font.size": 10,
            "axes.titlesize": 13,
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.bbox": "tight",
            "savefig.dpi": 180,
        }
    )


def plot_quality(benchmark: pd.DataFrame) -> None:
    subset = benchmark[benchmark.n_assets >= 50].copy()
    pivot = subset.pivot(index="n_assets", columns="solver", values="relative_shortfall_vs_gurobi") * 100
    x = np.arange(len(pivot.index))
    width = 0.25
    fig, ax = plt.subplots(figsize=(8.2, 4.7))
    for offset, solver in zip((-width, 0.0, width), ["Gurobi", "SCIP (SMAC)", "MOSEK"]):
        ax.bar(x + offset, pivot[solver], width, label=solver, color=COLORS[solver])
    ax.set_xticks(x, [f"n={n}" for n in pivot.index])
    ax.set_ylabel("Incumbent shortfall vs Gurobi (%)")
    ax.set_title("Equal-budget solution quality at the larger scales")
    ax.legend(frameon=False, ncol=3)
    ax.grid(axis="y", color="#D9DDE2", linewidth=0.7)
    fig.savefig(FIGURES / "equal_budget_shortfall.png")
    fig.savefig(FIGURES / "equal_budget_shortfall.pdf")
    plt.close(fig)


def plot_robustness(robustness: pd.DataFrame) -> None:
    frame = robustness.set_index("n_assets")
    x = np.arange(len(frame))
    fig, ax = plt.subplots(figsize=(8.2, 4.7))
    ax.plot(x, frame.mean_relative_shortfall * 100, marker="o", linewidth=2.2, color="#087E8B", label="Mean")
    ax.plot(x, frame.worst_relative_shortfall * 100, marker="s", linewidth=2.2, color="#C14953", label="Worst")
    ax.fill_between(
        x,
        frame.mean_relative_shortfall.to_numpy() * 100,
        frame.worst_relative_shortfall.to_numpy() * 100,
        color="#B8D8D8",
        alpha=0.45,
    )
    ax.set_xticks(x, [f"n={n}" for n in frame.index])
    ax.set_ylabel("Shortfall vs best-known Gurobi incumbent (%)")
    ax.set_title("SCIP champion robustness across three random seeds")
    ax.legend(frameon=False)
    ax.grid(axis="y", color="#D9DDE2", linewidth=0.7)
    fig.savefig(FIGURES / "scip_seed_robustness.png")
    fig.savefig(FIGURES / "scip_seed_robustness.pdf")
    plt.close(fig)


def plot_tuning_progress() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8), sharey=False)
    for ax, folder, title in zip(
        axes,
        ["n50_k10", "n100_k15", "n250_k20"],
        ["n=50, K=10", "n=100, K=15", "n=250, K=20"],
    ):
        frame = pd.read_csv(RAW / folder / "scip_smac_trial_log.csv")
        y = pd.to_numeric(frame["relative_objective_error"], errors="coerce") * 100
        scorable = frame.get("scorable", pd.Series(True, index=frame.index)).astype(bool)
        ax.scatter(frame["trial"], y, c=np.where(scorable, "#087E8B", "#C14953"), s=24, alpha=0.85)
        running = y.where(scorable).cummin()
        ax.plot(frame["trial"], running, color="#30343B", linewidth=1.5)
        ax.set_title(title)
        ax.set_xlabel("SMAC trial")
        ax.grid(axis="y", color="#E1E4E8", linewidth=0.6)
    axes[0].set_ylabel("Trial shortfall (%)")
    fig.suptitle("Tuning observations and running best quality", y=1.03, fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "smac_tuning_progress.png")
    fig.savefig(FIGURES / "smac_tuning_progress.pdf")
    plt.close(fig)


def write_manifest(benchmark: pd.DataFrame, robustness: pd.DataFrame) -> None:
    manifest = {
        "study": "SMAC3 tuning of SCIP for cardinality-constrained index tracking",
        "objective": "minimize x^T Q x + q^T x",
        "scales": benchmark[["n_assets", "cardinality", "time_budget_s", "reference_kind"]]
        .drop_duplicates()
        .to_dict(orient="records"),
        "software_environment": {
            "python": "3.11.11",
            "numpy": "2.4.6",
            "pandas": "2.3.2",
            "cvxpy": "1.7.2",
            "smac": "2.4.0",
            "ConfigSpace": "1.2.0",
            "PySCIPOpt": "6.2.1",
            "Gurobi": "12.0.2",
            "matplotlib": "3.10.6",
            "openpyxl": "3.1.5",
        },
        "data": {
            "workbook": "SP500.xlsx (not redistributed)",
            "sheets": ["AssetPrices", "IndexPrices"],
            "price_observations": 783,
            "return_observations": 782,
            "date_range": ["2009-01-01", "2023-12-28"],
            "available_asset_columns": 428,
        },
        "champion_source_trials": robustness[["n_assets", "source_trial"]].to_dict(orient="records"),
        "scope_note": "The publication reports only the convex quadratic MIQP formulation.",
    }
    (PROCESSED / "experiment_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def main() -> None:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    _style()
    benchmark = build_benchmark_summary()
    robustness = build_robustness_summary()
    build_rescore_summary()
    plot_quality(benchmark)
    plot_robustness(robustness)
    plot_tuning_progress()
    write_manifest(benchmark, robustness)
    print(f"Wrote {len(benchmark)} benchmark rows and {len(robustness)} champion summaries.")


if __name__ == "__main__":
    main()
