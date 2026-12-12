"""SMAC3 target and fixed-budget tuning workflow."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

import cvxpy as cp
import numpy as np
import pandas as pd

from .configspace import build_configspace, normalize_configuration
from .model import solve_portfolio, valid_incumbent


def relative_shortfall(objective: float, reference: float) -> float:
    """Non-negative incumbent shortfall for a minimization problem."""
    if not np.isfinite(objective) or not np.isfinite(reference):
        raise ValueError("Both objectives must be finite.")
    return max(0.0, float(objective - reference)) / max(abs(float(reference)), 1e-12)


@dataclass
class FixedBudgetTarget:
    """Rank feasible SCIP incumbents primarily by quality under one time budget."""

    q_matrix: np.ndarray
    q_vector: np.ndarray
    cardinality: int
    reference_objective: float
    time_limit_s: float
    log_path: Path
    penalty: float = 1_000_000.0
    quality_weight: float = 100.0
    time_weight: float = 0.01
    accounting_grace_s: float = 2.0
    records: list[dict[str, Any]] = field(default_factory=list)

    def __post_init__(self):
        if not np.isfinite(self.reference_objective):
            raise ValueError("A finite reference objective is required.")
        if not np.isfinite(self.time_limit_s) or self.time_limit_s <= 0:
            raise ValueError("The time budget must be positive and finite.")

    def __call__(self, configuration, seed: int = 0) -> float:
        parameters = normalize_configuration(dict(configuration))
        result = solve_portfolio(
            self.q_matrix,
            self.q_vector,
            self.cardinality,
            cp.SCIP,
            self.time_limit_s,
            parameters,
            random_seed=seed,
        )
        feasible = valid_incumbent(result)
        within_budget = result["solve_time_s"] <= self.time_limit_s + self.accounting_grace_s
        shortfall = (
            relative_shortfall(result["objective"], self.reference_objective)
            if feasible
            else float("nan")
        )
        cost = self.penalty
        if feasible and within_budget:
            cost = self.quality_weight * shortfall + self.time_weight * min(
                result["solve_time_s"] / self.time_limit_s, 1.0
            )
        row = {
            "trial": len(self.records) + 1,
            "seed": int(seed),
            "status": result.get("status"),
            "solve_time_s": result["solve_time_s"],
            "objective": result.get("objective"),
            "relative_shortfall": shortfall,
            "constraints_ok": result.get("constraints_ok", False),
            "within_budget": within_budget,
            "cost": float(cost),
            "configuration": json.dumps(parameters, sort_keys=True),
        }
        self.records.append(row)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(self.records).to_csv(self.log_path, index=False)
        print(
            f"trial={row['trial']:03d} status={row['status']} "
            f"time={row['solve_time_s']:.2f}s shortfall={shortfall:.4%} cost={cost:.6g}"
        )
        return float(cost)


def run_smac(
    target: FixedBudgetTarget,
    n_trials: int,
    output_directory: str | Path,
    seed: int = 42,
    initial_configurations: list[Mapping[str, Any]] | None = None,
):
    """Run sequential SMAC; SCIP's internal timer supplies the per-trial limit."""
    from ConfigSpace import Configuration
    from smac import HyperparameterOptimizationFacade, Scenario

    space = build_configspace(seed)
    scenario = Scenario(
        configspace=space,
        deterministic=False,
        n_trials=int(n_trials),
        trial_walltime_limit=None,
        crash_cost=target.penalty,
        output_directory=Path(output_directory),
        seed=seed,
    )
    additional = [
        Configuration(space, values=dict(config)) for config in initial_configurations or []
    ]
    initial_design = None
    if additional:
        initial_design = HyperparameterOptimizationFacade.get_initial_design(
            scenario, n_configs=max(2, min(5, n_trials // 6)), additional_configs=additional
        )
    smac = HyperparameterOptimizationFacade(
        scenario=scenario,
        # SMAC 2.4 inspects the callable's __code__ when creating run metadata.
        target_function=target.__call__,
        initial_design=initial_design,
        overwrite=True,
    )
    incumbent = smac.optimize()
    return normalize_configuration(dict(incumbent))
