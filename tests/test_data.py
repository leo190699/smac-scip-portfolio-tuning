import numpy as np

from smac_scip_portfolio.data import coefficients_from_returns


def test_quadratic_matrix_is_positive_semidefinite():
    rng = np.random.default_rng(42)
    assets = rng.normal(size=(200, 8))
    benchmark = 0.2 * assets[:, 0] + rng.normal(scale=0.5, size=200)
    q_matrix, q_vector = coefficients_from_returns(assets, benchmark)
    assert q_matrix.shape == (8, 8)
    assert q_vector.shape == (8,)
    assert np.linalg.eigvalsh(q_matrix).min() >= -1e-10


def test_coefficients_match_expanded_tracking_variance():
    rng = np.random.default_rng(7)
    assets = rng.normal(size=(100, 4))
    benchmark = rng.normal(size=100)
    weights = np.array([0.1, 0.2, 0.3, 0.4])
    q_matrix, q_vector = coefficients_from_returns(assets, benchmark)
    lhs = weights @ q_matrix @ weights + q_vector @ weights + np.var(benchmark, ddof=1)
    rhs = np.var(assets @ weights - benchmark, ddof=1)
    assert np.isclose(lhs, rhs)
