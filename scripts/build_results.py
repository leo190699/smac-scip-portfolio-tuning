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
COLORS = {
    "ink": "#18212B",
    "muted": "#65727E",
    "grid": "#DCE3E8",
    "soft": "#F4F7F8",
    "Gurobi": "#263238",
    "MOSEK": "#D88414",
    "SCIP (SMAC)": "#007C83",
    "accent": "#C94F5B",
}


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
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "text.color": COLORS["ink"],
            "axes.labelcolor": COLORS["ink"],
            "axes.edgecolor": COLORS["ink"],
            "axes.titlesize": 14,
            "axes.titleweight": 600,
            "axes.labelsize": 9.5,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "xtick.color": COLORS["muted"],
            "ytick.color": COLORS["muted"],
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "legend.frameon": False,
            "legend.fontsize": 8.5,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.22,
            "savefig.dpi": 240,
        }
    )


def _save_figure(fig: plt.Figure, name: str) -> None:
    fig.savefig(FIGURES / f"{name}.png", facecolor="white")
    fig.savefig(
        FIGURES / f"{name}.pdf",
        facecolor="white",
        metadata={"Title": name.replace("_", " ").title(), "Creator": "Matplotlib"},
    )
    plt.close(fig)


def plot_quality(benchmark: pd.DataFrame) -> None:
    subset = benchmark[benchmark.n_assets >= 50].copy()
    pivot = subset.pivot(index="n_assets", columns="solver", values="relative_shortfall_vs_gurobi") * 100
    y_positions = np.arange(len(pivot.index))[::-1]
    fig, ax = plt.subplots(figsize=(8.4, 4.65))
    fig.subplots_adjust(left=0.17, right=0.96, top=0.76, bottom=0.19)

    for y, n_assets in zip(y_positions, pivot.index):
        scip = float(pivot.loc[n_assets, "SCIP (SMAC)"])
        mosek = float(pivot.loc[n_assets, "MOSEK"])
        reduction = 100.0 * (mosek - scip) / mosek
        ax.hlines(y, scip, mosek, color="#AAB7BF", linewidth=2.2, zorder=1)
        ax.scatter(scip, y, s=105, color=COLORS["SCIP (SMAC)"], edgecolor="white", linewidth=1.2, zorder=3)
        ax.scatter(mosek, y, s=105, color=COLORS["MOSEK"], marker="s", edgecolor="white", linewidth=1.2, zorder=3)
        ax.annotate(
            f"SCIP  {scip:.3f}%",
            (scip, y), xytext=(-8, 11), textcoords="offset points",
            ha="right", va="bottom", color=COLORS["SCIP (SMAC)"], fontsize=8.6, fontweight=600,
        )
        ax.annotate(
            f"MOSEK  {mosek:.3f}%",
            (mosek, y), xytext=(8, 11), textcoords="offset points",
            ha="left", va="bottom", color=COLORS["MOSEK"], fontsize=8.6, fontweight=600,
        )
        ax.text(
            (scip + mosek) / 2, y - 0.20, f"{reduction:.0f}% smaller gap",
            ha="center", va="top", fontsize=8.2, color=COLORS["muted"],
        )

    ax.axvline(0, color=COLORS["Gurobi"], linewidth=1.1)
    ax.text(0.008, y_positions.max() + 0.55, "Gurobi reference", ha="left", va="center", fontsize=8.4, color=COLORS["Gurobi"], fontweight=600)
    ax.set_yticks(y_positions, [f"{n}\nassets" for n in pivot.index])
    ax.set_xlim(-0.015, 1.08)
    ax.set_ylim(-0.55, len(pivot.index) - 0.35)
    ax.set_xlabel("Objective shortfall relative to the best-known Gurobi incumbent (%)", labelpad=10)
    ax.grid(axis="x", color=COLORS["grid"], linewidth=0.75)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0)
    fig.text(0.08, 0.92, "Tuned SCIP narrows the quality gap", fontsize=17, fontweight=600, color=COLORS["ink"])
    fig.text(0.08, 0.855, "Equal solver budgets; lower incumbent shortfall is better", fontsize=10, color=COLORS["muted"])
    fig.text(0.08, 0.045, "Gurobi is the 0% reference. Larger-scale optimality is not proven.", fontsize=8.2, color=COLORS["muted"])
    _save_figure(fig, "equal_budget_shortfall")


def plot_robustness(robustness: pd.DataFrame) -> None:
    champion_trials = dict(zip(robustness.n_assets.astype(int), robustness.source_trial.astype(int)))
    folders = {50: "n50_k10", 100: "n100_k15", 250: "n250_k20"}
    runs = []
    for n_assets, folder in folders.items():
        frame = pd.read_csv(RAW / folder / "scip_finalist_runs.csv")
        frame = frame[frame.source_trial == champion_trials[n_assets]].copy()
        frame["n_assets"] = n_assets
        runs.append(frame)
    runs = pd.concat(runs, ignore_index=True)
    runs["shortfall_percent"] = 100 * runs["relative_shortfall"]

    x = np.arange(3)
    offsets = {0: -0.08, 1: 0.0, 2: 0.08}
    markers = {0: "o", 1: "s", 2: "^"}
    fig, ax = plt.subplots(figsize=(8.4, 4.7))
    fig.subplots_adjust(left=0.12, right=0.96, top=0.76, bottom=0.20)

    for index, n_assets in enumerate((50, 100, 250)):
        values = runs.loc[runs.n_assets == n_assets, "shortfall_percent"]
        ax.vlines(index, values.min(), values.max(), color="#9BB2B6", linewidth=4.0, alpha=0.55, zorder=1)
        for row in runs[runs.n_assets == n_assets].itertuples():
            ax.scatter(
                index + offsets[int(row.seed)], row.shortfall_percent,
                s=62, marker=markers[int(row.seed)], color=COLORS["SCIP (SMAC)"],
                edgecolor="white", linewidth=1.0, zorder=3,
            )
        mean = float(values.mean())
        ax.scatter(index, mean, s=145, marker="D", color=COLORS["ink"], edgecolor="white", linewidth=1.2, zorder=4)
        ax.annotate(
            f"mean {mean:.3f}%", (index, mean), xytext=(0, -20), textcoords="offset points",
            ha="center", va="top", fontsize=8.5, color=COLORS["ink"], fontweight=600,
        )

    ax.set_xticks(x, ["50 assets\nK = 10", "100 assets\nK = 15", "250 assets\nK = 20"])
    ax.set_xlim(-0.45, 2.45)
    ax.set_ylim(0, max(0.92, runs.shortfall_percent.max() * 1.2))
    ax.set_ylabel("Shortfall vs best-known Gurobi incumbent (%)", labelpad=9)
    ax.grid(axis="y", color=COLORS["grid"], linewidth=0.75)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0)
    handles = [
        plt.Line2D([], [], marker=markers[seed], linestyle="", markersize=6.5, color=COLORS["SCIP (SMAC)"], label=f"seed {seed}")
        for seed in (0, 1, 2)
    ]
    handles.append(plt.Line2D([], [], marker="D", linestyle="", markersize=7, color=COLORS["ink"], label="mean"))
    ax.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.12), handletextpad=0.4, columnspacing=1.4)
    fig.text(0.08, 0.92, "Champion quality is stable across seeds", fontsize=17, fontweight=600, color=COLORS["ink"])
    fig.text(0.08, 0.855, "Three independent SCIP runs per scale; every returned portfolio is feasible", fontsize=10, color=COLORS["muted"])
    fig.text(0.08, 0.045, "Diamonds show the mean; vertical ranges show the observed seed spread.", fontsize=8.2, color=COLORS["muted"])
    _save_figure(fig, "scip_seed_robustness")


def plot_tuning_progress() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(11.8, 4.25), sharey=True)
    fig.subplots_adjust(left=0.07, right=0.98, top=0.73, bottom=0.22, wspace=0.17)
    for ax, folder, title in zip(
        axes,
        ["n50_k10", "n100_k15", "n250_k20"],
        ["50 assets\nK = 10", "100 assets\nK = 15", "250 assets\nK = 20"],
    ):
        frame = pd.read_csv(RAW / folder / "scip_smac_trial_log.csv")
        y = pd.to_numeric(frame["relative_objective_error"], errors="coerce") * 100
        scorable = frame.get("scorable", pd.Series(True, index=frame.index)).astype(bool)
        ax.scatter(
            frame.loc[scorable, "trial"], y[scorable], s=31, color=COLORS["SCIP (SMAC)"],
            alpha=0.82, edgecolor="white", linewidth=0.55, zorder=2,
        )
        if (~scorable).any():
            ax.scatter(
                frame.loc[~scorable, "trial"], y[~scorable], s=26, color="#AEB8BF",
                marker="x", linewidth=1.2, alpha=0.82, zorder=2,
            )
        running = y.where(scorable).cummin().ffill()
        ax.step(frame["trial"], running, where="post", color=COLORS["ink"], linewidth=2.0, zorder=3)
        eligible = y.where(scorable)
        best_index = eligible.idxmin()
        best_trial = int(frame.loc[best_index, "trial"])
        best_value = float(eligible.loc[best_index])
        ax.scatter(best_trial, best_value, s=115, facecolor="white", edgecolor=COLORS["MOSEK"], linewidth=2.0, zorder=4)
        ax.annotate(
            f"best {best_value:.2f}%", (best_trial, best_value), xytext=(6, 9),
            textcoords="offset points", ha="left", va="bottom",
            fontsize=7.8, color=COLORS["ink"], fontweight=600,
        )
        ax.set_title(title, pad=10, color=COLORS["ink"])
        ax.set_xlabel("SMAC trial")
        ax.grid(axis="y", color=COLORS["grid"], linewidth=0.7)
        ax.spines[["left", "bottom"]].set_visible(False)
        ax.tick_params(axis="both", length=0)
        ax.text(
            0.98, 0.96, f"{int(scorable.sum())}/{len(frame)} scored",
            transform=ax.transAxes, ha="right", va="top", fontsize=7.7, color=COLORS["muted"],
        )
    axes[0].set_ylabel("Trial shortfall (%)")
    axes[0].set_ylim(0, 4.25)
    scored = plt.Line2D([], [], marker="o", linestyle="", markersize=5.5, color=COLORS["SCIP (SMAC)"], label="scored trial")
    censored = plt.Line2D([], [], marker="x", linestyle="", markersize=5.5, color="#AEB8BF", label="censored trial")
    incumbent = plt.Line2D([], [], color=COLORS["ink"], linewidth=2, label="running best")
    fig.legend(handles=[scored, censored, incumbent], ncol=3, loc="lower center", bbox_to_anchor=(0.5, 0.055), columnspacing=1.8)
    fig.text(0.055, 0.92, "SMAC progressively improves incumbent quality", fontsize=17, fontweight=600, color=COLORS["ink"])
    fig.text(0.055, 0.855, "Each point is one SCIP configuration; the dark line tracks the best scorable trial", fontsize=10, color=COLORS["muted"])
    _save_figure(fig, "smac_tuning_progress")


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
