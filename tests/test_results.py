from pathlib import Path

from smac_scip_portfolio.results import assert_benchmark_consistency, load_published_results
from smac_scip_portfolio.tuning import relative_shortfall


ROOT = Path(__file__).resolve().parents[1]


def test_published_benchmark_is_consistent():
    benchmark, robustness = load_published_results(ROOT)
    assert_benchmark_consistency(benchmark)
    assert len(benchmark) == 12
    assert set(benchmark.n_assets) == {30, 50, 100, 250}
    assert len(robustness) == 3
    assert robustness.feasible_rate.eq(1.0).all()
    assert robustness.source_trial.tolist() == [27, 23, 14]


def test_scip_beats_mosek_on_large_instance_quality():
    benchmark, _ = load_published_results(ROOT)
    large = benchmark[benchmark.n_assets >= 50]
    pivot = large.pivot(index="n_assets", columns="solver", values="relative_shortfall_vs_gurobi")
    assert (pivot["SCIP (SMAC)"] < pivot["MOSEK"]).all()


def test_relative_shortfall_is_one_sided():
    assert relative_shortfall(-11.0, -10.0) == 0.0
    assert relative_shortfall(-9.0, -10.0) == 0.1


def test_published_results_reject_changed_shortfall():
    import pytest
    benchmark, _ = load_published_results(ROOT)
    benchmark.loc[1, "relative_shortfall_vs_gurobi"] = 0.25
    with pytest.raises(ValueError, match="shortfalls"):
        assert_benchmark_consistency(benchmark)
