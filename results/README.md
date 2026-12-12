# Result Provenance

`raw/` contains frozen machine-readable artifacts from the completed experiments. These files are never rewritten by the publication build. `processed/` contains normalized cross-scale tables and champion configurations from the publication run. Use `make results` to validate the frozen tables. The original aggregation scripts are not distributed.

## Reference semantics

| Scale | Reference |
|---|---|
| `n=30, K=5` | Proven Gurobi optimum, numerically confirmed by MOSEK |
| `n=50, K=10` | Best known feasible Gurobi incumbent at the time limit |
| `n=100, K=15` | Best known feasible Gurobi incumbent at the time limit |
| `n=250, K=20` | Best known feasible Gurobi incumbent at the time limit |

The `n=30` head-to-head output was preserved as a small JSON transcription because no final benchmark CSV was emitted by that early notebook version. Its tuning report and trial log are retained alongside it. All larger-scale benchmark and validation rows are read directly from their original CSV/JSON files.

The `n250_k20/rescore_trials_2_3_22` directory is a targeted audit. Its `champion_source_trial=3` means best within that three-trial subset only. The global `n=250` champion remains trial 14.
