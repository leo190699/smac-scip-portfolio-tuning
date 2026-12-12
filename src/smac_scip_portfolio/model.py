"""CVXPY model, solver adapters, and solution diagnostics."""

from __future__ import annotations

import time
from typing import Any, Mapping

import cvxpy as cp
import numpy as np


FEASIBLE_STATUSES = {cp.OPTIMAL, cp.OPTIMAL_INACCURATE, "user_limit"}


def quadratic_objective(q_matrix: np.ndarray, q_vector: np.ndarray, weights: np.ndarray) -> float:
    weights = np.asarray(weights, dtype=float).reshape(-1)
    return float(weights @ q_matrix @ weights + q_vector @ weights)


def build_problem(q_matrix: np.ndarray, q_vector: np.ndarray, cardinality: int):
    """Build the convex MIQP with an exact number of selected binary variables."""
    n_assets = int(np.asarray(q_vector).size)
    if not 1 <= cardinality <= n_assets:
        raise ValueError("cardinality must lie between one and the number of assets")
    weights = cp.Variable(n_assets, nonneg=True, name="weights")
    selected = cp.Variable(n_assets, boolean=True, name="selected")
    problem = cp.Problem(
        cp.Minimize(cp.quad_form(weights, q_matrix) + q_vector @ weights),
        [cp.sum(weights) == 1, cp.sum(selected) == cardinality, weights <= selected],
    )
    return problem, weights, selected


def solution_diagnostics(
    q_matrix: np.ndarray,
    q_vector: np.ndarray,
    weights: np.ndarray | None,
    selected: np.ndarray | None,
    cardinality: int,
    feasibility_tolerance: float = 1e-6,
) -> dict[str, Any]:
    if weights is None or selected is None:
        return {"constraints_ok": False}
    weights = np.asarray(weights, dtype=float).reshape(-1)
    selected = np.asarray(selected, dtype=float).reshape(-1)
    if (
        weights.size != np.size(q_vector)
        or selected.size != weights.size
        or not np.isfinite(weights).all()
        or not np.isfinite(selected).all()
        or not np.isfinite(feasibility_tolerance)
        or feasibility_tolerance <= 0
    ):
        return {"constraints_ok": False}
    tolerance = max(1e-6, 5.0 * float(feasibility_tolerance))
    result = {
        "objective": quadratic_objective(q_matrix, q_vector, weights),
        "active_assets": int(np.count_nonzero(np.abs(weights) > tolerance)),
        "max_binary_violation": float(np.max(np.minimum(np.abs(selected), np.abs(1 - selected)))),
        "binary_selected": int(np.count_nonzero(selected > 0.5)),
        "sum_weights": float(weights.sum()),
        "min_weight": float(weights.min()),
        "max_link_violation": float(np.max(weights - selected)),
    }
    result["constraints_ok"] = bool(
        np.isfinite(result["objective"])
        and result["max_binary_violation"] <= tolerance
        and abs(selected.sum() - cardinality) <= tolerance
        and result["active_assets"] <= cardinality
        and result["binary_selected"] == cardinality
        and abs(result["sum_weights"] - 1.0) <= tolerance
        and result["min_weight"] >= -tolerance
        and result["max_link_violation"] <= tolerance
    )
    return result


def valid_incumbent(result: Mapping[str, Any]) -> bool:
    """Require a usable solver status, checked constraints and a finite objective."""
    return bool(
        result.get("status") in FEASIBLE_STATUSES
        and result.get("constraints_ok", False)
        and np.isfinite(_safe_float(result.get("objective")))
    )


def _safe_float(value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return float("nan")
    return number if np.isfinite(number) else float("nan")


def _native_progress(problem: cp.Problem, solver: str) -> dict[str, float]:
    progress = {"best_bound": float("nan"), "mip_gap": float("nan"), "node_count": float("nan")}
    extra = getattr(getattr(problem, "solver_stats", None), "extra_stats", None)
    try:
        if solver == cp.GUROBI and extra is not None:
            if getattr(extra, "SolCount", 0) > 0:
                progress["best_bound"] = _safe_float(extra.ObjBound)
                progress["mip_gap"] = _safe_float(extra.MIPGap)
            progress["node_count"] = _safe_float(extra.NodeCount)
        elif solver == cp.SCIP and isinstance(extra, dict):
            model = extra.get("model")
            if model is not None:
                progress["best_bound"] = _safe_float(model.getDualbound())
                progress["mip_gap"] = _safe_float(model.getGap())
                progress["node_count"] = _safe_float(model.getNNodes())
    except Exception:
        pass
    return progress


def solve_portfolio(
    q_matrix: np.ndarray,
    q_vector: np.ndarray,
    cardinality: int,
    solver: str,
    time_limit: float,
    scip_parameters: Mapping[str, Any] | None = None,
    random_seed: int = 0,
) -> dict[str, Any]:
    """Solve once and return recomputed objective, feasibility, and native progress."""
    if not np.isfinite(time_limit) or time_limit <= 0:
        raise ValueError("time_limit must be positive and finite.")
    problem, weights, selected = build_problem(q_matrix, q_vector, cardinality)
    kwargs: dict[str, Any] = {"solver": solver, "verbose": False}
    if solver == cp.SCIP:
        parameters = dict(scip_parameters or {})
        parameters["limits/time"] = float(time_limit)
        parameters.setdefault("randomization/randomseedshift", int(random_seed))
        parameters.setdefault("randomization/permutationseed", int(random_seed))
        parameters.setdefault("randomization/lpseed", int(random_seed))
        kwargs["scip_params"] = parameters
    elif solver == cp.GUROBI:
        kwargs.update(TimeLimit=float(time_limit), OutputFlag=0)
    elif solver == cp.MOSEK:
        kwargs["mosek_params"] = {"MSK_DPAR_OPTIMIZER_MAX_TIME": float(time_limit)}

    result: dict[str, Any] = {
        "solver": str(solver),
        "status": "solver_failed",
        "constraints_ok": False,
        "objective": None,
    }
    started = time.perf_counter()
    try:
        problem.solve(**kwargs)
        result["status"] = problem.status
    except Exception as exc:
        result["exception"] = repr(exc)
    result["solve_time_s"] = float(time.perf_counter() - started)
    result.update(_native_progress(problem, solver))
    if problem.value is not None and weights.value is not None and selected.value is not None:
        result["weights"] = np.asarray(weights.value, dtype=float).reshape(-1)
        result["selection"] = np.asarray(selected.value, dtype=float).reshape(-1)
        tolerance = float((scip_parameters or {}).get("numerics/feastol", 1e-6))
        result.update(
            solution_diagnostics(
                q_matrix, q_vector, result["weights"], result["selection"], cardinality, tolerance
            )
        )
    return result


def financial_metrics(
    asset_returns: np.ndarray, benchmark_returns: np.ndarray, weights: np.ndarray
) -> dict[str, float]:
    portfolio = np.asarray(asset_returns) @ np.asarray(weights).reshape(-1)
    benchmark = np.asarray(benchmark_returns).reshape(-1)
    if portfolio.shape != benchmark.shape or portfolio.size < 2:
        raise ValueError("Expected at least two matched observations.")
    tracking = portfolio - benchmark
    return {
        "expected_return": float(np.mean(portfolio)),
        "portfolio_variance": float(np.var(portfolio, ddof=1)),
        "tracking_error_variance": float(np.var(tracking, ddof=1)),
    }
