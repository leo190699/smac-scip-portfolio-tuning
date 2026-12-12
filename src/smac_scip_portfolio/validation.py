"""Multi-seed validation and equal-budget comparison helpers."""

from __future__ import annotations

import math
from typing import Any, Iterable, Mapping

import cvxpy as cp
import pandas as pd

from .model import solve_portfolio, valid_incumbent
from .tuning import relative_shortfall


def validate_scip_configuration(
    q_matrix,
    q_vector,
    cardinality: int,
    parameters: Mapping[str, Any],
    reference_objective: float,
    time_limit_s: float,
    seeds: Iterable[int] = (0, 1, 2),
) -> pd.DataFrame:
    if not pd.notna(reference_objective) or not math.isfinite(reference_objective):
        raise ValueError("A finite reference objective is required.")
    rows = []
    for seed in seeds:
        result = solve_portfolio(
            q_matrix, q_vector, cardinality, cp.SCIP, time_limit_s, parameters, seed
        )
        result["seed"] = int(seed)
        result["feasible"] = valid_incumbent(result)
        if not result["feasible"]:
            result["objective"] = float("nan")
        result["relative_shortfall"] = (
            relative_shortfall(result["objective"], reference_objective)
            if result["feasible"]
            else float("nan")
        )
        rows.append(
            {key: value for key, value in result.items() if key not in {"weights", "selection"}}
        )
    if not rows:
        raise ValueError("Provide at least one seed.")
    return pd.DataFrame(rows)


def summarize_validation(runs: pd.DataFrame) -> dict[str, float]:
    """Count every attempt, but only aggregate quality for valid incumbents."""
    if runs.empty:
        raise ValueError("Cannot summarize an empty validation set.")
    feasible = runs.apply(valid_incumbent, axis=1)
    valid = runs.loc[feasible]
    return {
        "runs": int(len(runs)),
        "feasible_rate": float(feasible.mean()),
        "mean_time_s": float(runs["solve_time_s"].mean()),
        "best_objective": float(valid["objective"].min()),
        "mean_objective": float(valid["objective"].mean()),
        "worst_objective": float(valid["objective"].max()),
        "mean_relative_shortfall": float(valid["relative_shortfall"].mean()),
        "worst_relative_shortfall": float(valid["relative_shortfall"].max()),
    }
