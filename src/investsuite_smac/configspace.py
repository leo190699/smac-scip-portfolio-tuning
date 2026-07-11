"""Search space for the 17 tuned SCIP parameters."""

from __future__ import annotations

from typing import Any, Mapping


DEFAULT_SCIP_PARAMETERS: dict[str, Any] = {
    "branching/preferbinary": True,
    "branching/scorefac": 0.167,
    "branching/scorefunc": "p",
    "heuristics/actconsdiving/freq": 10,
    "heuristics/adaptivediving/freq": 10,
    "heuristics/rins/freq": 10,
    "heuristics/rounding/freq": 10,
    "heuristics/shifting/freq": 1,
    "heuristics/veclendiving/freq": 10,
    "nodeselection/dfs/stdpriority": 0,
    "numerics/feastol": 1e-6,
    "presolving/donotaggr": False,
    "presolving/maxrounds": -1,
    "separating/clique/freq": 0,
    "separating/gomory/maxrounds": 5,
    "separating/maxrounds": 5,
    "separating/maxroundsroot": 10,
}


def build_configspace(seed: int = 42):
    """Construct a ConfigSpace 1.x search space with an explicit default."""
    from ConfigSpace import ConfigurationSpace
    from ConfigSpace.hyperparameters import (
        CategoricalHyperparameter,
        UniformFloatHyperparameter,
        UniformIntegerHyperparameter,
    )

    space = ConfigurationSpace(seed=seed)
    hyperparameters = [
        CategoricalHyperparameter("branching/preferbinary", [False, True], default_value=True),
        UniformFloatHyperparameter("branching/scorefac", 0.0, 1.0, default_value=0.167),
        CategoricalHyperparameter("branching/scorefunc", ["s", "p", "q"], default_value="p"),
        UniformIntegerHyperparameter("heuristics/actconsdiving/freq", -1, 50, default_value=10),
        UniformIntegerHyperparameter("heuristics/adaptivediving/freq", -1, 50, default_value=10),
        UniformIntegerHyperparameter("heuristics/rins/freq", -1, 50, default_value=10),
        UniformIntegerHyperparameter("heuristics/rounding/freq", -1, 50, default_value=10),
        UniformIntegerHyperparameter("heuristics/shifting/freq", -1, 50, default_value=1),
        UniformIntegerHyperparameter("heuristics/veclendiving/freq", -1, 50, default_value=10),
        UniformIntegerHyperparameter("nodeselection/dfs/stdpriority", -1_000_000, 1_000_000, default_value=0),
        UniformFloatHyperparameter("numerics/feastol", 1e-7, 1e-4, default_value=1e-6, log=True),
        CategoricalHyperparameter("presolving/donotaggr", [False, True], default_value=False),
        UniformIntegerHyperparameter("presolving/maxrounds", -1, 30, default_value=-1),
        UniformIntegerHyperparameter("separating/clique/freq", -1, 30, default_value=0),
        UniformIntegerHyperparameter("separating/gomory/maxrounds", 0, 20, default_value=5),
        UniformIntegerHyperparameter("separating/maxrounds", -1, 20, default_value=5),
        UniformIntegerHyperparameter("separating/maxroundsroot", -1, 50, default_value=10),
    ]
    space.add(hyperparameters)
    return space


def normalize_configuration(configuration: Mapping[str, Any]) -> dict[str, Any]:
    """Convert ConfigSpace scalar values into PySCIPOpt-compatible Python values."""
    normalized = dict(configuration)
    for key in ("branching/preferbinary", "presolving/donotaggr"):
        if key in normalized:
            normalized[key] = bool(normalized[key])
    for key, value in list(normalized.items()):
        if hasattr(value, "item"):
            normalized[key] = value.item()
    normalized.pop("limits/time", None)
    return normalized
