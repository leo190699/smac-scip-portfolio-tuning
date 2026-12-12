import numpy as np

from smac_scip_portfolio.model import build_problem, quadratic_objective, solution_diagnostics


def test_problem_shape_and_constraints():
    q_matrix = np.eye(5)
    q_vector = np.zeros(5)
    problem, weights, selected = build_problem(q_matrix, q_vector, cardinality=2)
    assert weights.shape == (5,)
    assert selected.shape == (5,)
    assert len(problem.constraints) == 3


def test_solution_diagnostics_accept_valid_cardinality_solution():
    q_matrix = np.eye(4)
    q_vector = np.zeros(4)
    weights = np.array([0.6, 0.4, 0.0, 0.0])
    selected = np.array([1.0, 1.0, 0.0, 0.0])
    diagnostics = solution_diagnostics(q_matrix, q_vector, weights, selected, cardinality=2)
    assert diagnostics["constraints_ok"]
    assert diagnostics["active_assets"] == 2
    assert diagnostics["objective"] == quadratic_objective(q_matrix, q_vector, weights)


def test_solution_diagnostics_reject_link_violation():
    diagnostics = solution_diagnostics(
        np.eye(3), np.zeros(3), np.array([0.5, 0.5, 0.0]), np.array([1.0, 0.0, 1.0]), 2
    )
    assert not diagnostics["constraints_ok"]
