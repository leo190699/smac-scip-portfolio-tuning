"""Regression tests for the solver boundary and multi-seed reporting."""

import numpy as np
import pandas as pd
import pytest

from smac_scip_portfolio import validation
from smac_scip_portfolio.data import coefficients_from_returns, load_portfolio_data
from smac_scip_portfolio.model import financial_metrics, solution_diagnostics
from smac_scip_portfolio.tuning import FixedBudgetTarget, relative_shortfall, run_smac


def test_returns_have_identical_start_and_end_dates(tmp_path):
    path = tmp_path / "example.xlsx"
    dates = pd.date_range("2020-01-01", periods=4)
    assets = pd.DataFrame({0: [100, 110, 121, 145.2]}, index=dates)
    index = pd.DataFrame({0: [100, 121, 145.2]}, index=dates[[0, 2, 3]])
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        assets.iloc[::-1].to_excel(writer, sheet_name="AssetPrices", header=False)
        index.to_excel(writer, sheet_name="IndexPrices", header=False)
    data = load_portfolio_data(path, 1)
    np.testing.assert_allclose(data.asset_returns[:, 0], [0.21, 0.20])
    np.testing.assert_allclose(data.asset_returns[:, 0], data.benchmark_returns)


@pytest.mark.parametrize("returns", [[1], [1, np.inf], [np.nan, 2]])
def test_invalid_covariance_input(returns):
    with pytest.raises(ValueError):
        coefficients_from_returns(np.asarray(returns)[:, None], returns)


def test_column_vector_does_not_broadcast_across_dates():
    metrics = financial_metrics(np.eye(2), [0.25, 0.75], np.array([[0.25], [0.75]]))
    assert metrics["tracking_error_variance"] == 0


@pytest.mark.parametrize("flags", [[0.7, 0.9, 0.4], [1.1, 0.9, 0], [1, 1, np.nan]])
def test_binary_bounds_and_integrality(flags):
    info = solution_diagnostics(np.eye(3), np.zeros(3), [0.5, 0.5, 0], flags, 2)
    assert not info["constraints_ok"]


def test_nonfinite_trial_gets_penalty(monkeypatch, tmp_path):
    with pytest.raises(ValueError):
        relative_shortfall(np.nan, 1)
    monkeypatch.setattr(
        "smac_scip_portfolio.tuning.solve_portfolio",
        lambda *a, **k: {
            "objective": np.nan,
            "status": "optimal",
            "constraints_ok": True,
            "solve_time_s": 1.0,
        },
    )
    target = FixedBudgetTarget(np.eye(2), np.zeros(2), 1, 1, 2, tmp_path / "trial.csv")
    assert target({}) == target.penalty


@pytest.mark.parametrize("include_valid", [True, False])
def test_failed_trials_count_in_rate_but_never_in_quality(monkeypatch, include_valid):
    results = [
        dict(status="solver_failed", solve_time_s=2.0),
        dict(status="user_limit", constraints_ok=False, objective=-20.0, solve_time_s=2.0),
    ]
    if include_valid:
        results.append(
            dict(status="user_limit", constraints_ok=True, objective=-9.0, solve_time_s=2.0)
        )
    monkeypatch.setattr(validation, "solve_portfolio", lambda *a: results.pop(0))
    runs = validation.validate_scip_configuration(
        np.eye(2), np.zeros(2), 1, {}, -10.0, 2, seeds=range(len(results))
    )
    summary = validation.summarize_validation(runs)
    assert summary["feasible_rate"] == pytest.approx(1 / 3 if include_valid else 0)
    if include_valid:
        assert summary["best_objective"] == -9.0
        assert summary["mean_relative_shortfall"] == pytest.approx(0.1)
    else:
        assert np.isnan(summary["mean_objective"])
        assert np.isnan(summary["worst_relative_shortfall"])


def test_smac_scip_end_to_end(tmp_path):
    pytest.importorskip("smac")
    pytest.importorskip("pyscipopt")
    target = FixedBudgetTarget(np.eye(3), np.zeros(3), 2, 0.5, 5, tmp_path / "trials.csv")
    winner = run_smac(target, 3, tmp_path / "smac")
    assert len(winner) == 17
    log = pd.read_csv(target.log_path)
    assert len(log) == 3
    assert (log["cost"] < target.penalty).any()
    assert log["objective"].min() == pytest.approx(0.5, abs=1e-3)
