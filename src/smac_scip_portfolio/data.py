"""Data preparation for the cardinality-constrained tracking MIQP."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class PortfolioData:
    """Aligned returns and coefficients of the constant-free tracking objective."""

    asset_returns: np.ndarray
    benchmark_returns: np.ndarray
    q_matrix: np.ndarray
    q_vector: np.ndarray
    dates: pd.Index

    @property
    def n_assets(self) -> int:
        return int(self.asset_returns.shape[1])

    @property
    def n_observations(self) -> int:
        return int(self.asset_returns.shape[0])


def coefficients_from_returns(
    asset_returns: np.ndarray, benchmark_returns: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Return Q and q for Var(Rx-r_b), omitting its constant term."""
    assets = np.asarray(asset_returns, dtype=float)
    benchmark = np.asarray(benchmark_returns, dtype=float).reshape(-1)
    if assets.ndim != 2 or assets.shape[0] != benchmark.size:
        raise ValueError("Asset and benchmark returns must share the same observations.")
    if assets.shape[0] < 2 or assets.shape[1] < 1:
        raise ValueError("At least two common returns and one asset are required.")
    if not np.isfinite(assets).all() or not np.isfinite(benchmark).all():
        raise ValueError("Returns must be finite.")
    covariance = np.cov(np.column_stack([assets, benchmark]), rowvar=False)
    n_assets = assets.shape[1]
    q_matrix = covariance[:n_assets, :n_assets]
    q_matrix = 0.5 * (q_matrix + q_matrix.T)
    q_vector = -2.0 * covariance[:n_assets, n_assets]
    return q_matrix, q_vector


def load_portfolio_data(
    workbook: str | Path,
    n_assets: int,
    asset_sheet: str = "AssetPrices",
    benchmark_sheet: str = "IndexPrices",
) -> PortfolioData:
    """Load price sheets, align dates, and compute simple returns and MIQP data."""
    if not isinstance(n_assets, (int, np.integer)) or n_assets < 1:
        raise ValueError("n_assets must be a positive integer.")
    workbook = Path(workbook)
    if not workbook.exists():
        raise FileNotFoundError(
            f"Missing {workbook}. Place SP500.xlsx in data/ or pass another workbook."
        )
    assets = pd.read_excel(
        workbook, sheet_name=asset_sheet, index_col=0, header=None, engine="openpyxl"
    ).iloc[:, :n_assets]
    benchmark = pd.read_excel(
        workbook, sheet_name=benchmark_sheet, index_col=0, header=None, engine="openpyxl"
    )
    if assets.shape[1] < n_assets:
        raise ValueError(f"Requested {n_assets} assets; workbook contains {assets.shape[1]}.")

    if benchmark.shape[1] != 1:
        raise ValueError("The benchmark sheet must have exactly one price column.")
    for frame in (assets, benchmark):
        frame.index = pd.to_datetime(frame.index, errors="raise")
        if frame.index.hasnans or not frame.index.is_unique:
            raise ValueError("Dates must be present and unique within each sheet.")
        values = frame.to_numpy(dtype=float)
        if np.isinf(values).any() or (values <= 0).any():
            raise ValueError("Observed prices must be finite and positive.")

    # An equal end date alone can hide a one-week vs two-week return mismatch.
    prices = pd.concat([assets, benchmark], axis=1, join="inner").sort_index()
    returns = prices.astype(float).pct_change(fill_method=None).dropna(how="any")
    asset_returns = returns.iloc[:, :n_assets]
    benchmark_series = returns.iloc[:, -1]
    dates = returns.index
    q_matrix, q_vector = coefficients_from_returns(
        asset_returns.to_numpy(dtype=float), benchmark_series.to_numpy(dtype=float)
    )
    return PortfolioData(
        asset_returns=asset_returns.to_numpy(dtype=float),
        benchmark_returns=benchmark_series.to_numpy(dtype=float),
        q_matrix=q_matrix,
        q_vector=q_vector,
        dates=dates,
    )
