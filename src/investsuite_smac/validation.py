"""Multi-seed validation and equal-budget comparison helpers."""

from __future__ import annotations

from typing import Any, Iterable, Mapping

import cvxpy as cp
import pandas as pd

from .model import solve_portfolio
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
    rows = []
    for seed in seeds:
        result = solve_portfolio(
            q_matrix, q_vector, cardinality, cp.SCIP, time_limit_s, parameters, seed
        )
        result["seed"] = int(seed)
        result["relative_shortfall"] = (
            relative_shortfall(result["objective"], reference_objective)
            if result.get("objective") is not None
            else float("nan")
        )
        rows.append({key: value for key, value in result.items() if key not in {"weights", "selection"}})
    return pd.DataFrame(rows)


def summarize_validation(runs: pd.DataFrame) -> dict[str, float]:
    return {
        "runs": int(len(runs)),
        "feasible_rate": float(runs["constraints_ok"].mean()),
        "mean_time_s": float(runs["solve_time_s"].mean()),
        "best_objective": float(runs["objective"].min()),
        "mean_objective": float(runs["objective"].mean()),
        "worst_objective": float(runs["objective"].max()),
        "mean_relative_shortfall": float(runs["relative_shortfall"].mean()),
        "worst_relative_shortfall": float(runs["relative_shortfall"].max()),
    }
