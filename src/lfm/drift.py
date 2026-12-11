"""Distribution-change measures used by data understanding and the monitor.

PSI bins come from the reference sample only, so a new chunk never changes
the bins it is judged against. Missing values (BAF encodes them as negative
numbers in some columns) get their own bin.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

EPS = 1e-4


def is_categorical(s: pd.Series, max_levels: int = 20) -> bool:
    return not pd.api.types.is_numeric_dtype(s) or s.nunique() <= max_levels


def psi_from_shares(p: np.ndarray, q: np.ndarray, eps: float = EPS) -> float:
    """PSI = sum (q - p) * ln(q / p); empty bins are floored at eps."""
    p = np.clip(np.asarray(p, float), eps, None)
    q = np.clip(np.asarray(q, float), eps, None)
    return float(np.sum((q - p) * np.log(q / p)))


def categorical_shares(ref: pd.Series, cur: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    levels = sorted(set(ref.unique()) | set(cur.unique()), key=str)
    p = ref.value_counts(normalize=True).reindex(levels, fill_value=0).to_numpy()
    q = cur.value_counts(normalize=True).reindex(levels, fill_value=0).to_numpy()
    return p, q


def numeric_shares(
    ref: np.ndarray,
    cur: np.ndarray,
    bins: int = 10,
    missing_if_negative: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """Quantile bins from the reference; optional extra bin for negative = missing."""
    ref = np.asarray(ref, float)
    cur = np.asarray(cur, float)
    ref_miss = ref < 0 if missing_if_negative else np.zeros(len(ref), bool)
    cur_miss = cur < 0 if missing_if_negative else np.zeros(len(cur), bool)
    ref_ok, cur_ok = ref[~ref_miss], cur[~cur_miss]
    if len(ref_ok):
        edges = np.unique(np.quantile(ref_ok, np.linspace(0, 1, bins + 1)[1:-1]))
    else:
        edges = np.array([])
    n_bins = len(edges) + 1
    p = np.bincount(np.searchsorted(edges, ref_ok, side="right"), minlength=n_bins) / len(ref)
    q = np.bincount(np.searchsorted(edges, cur_ok, side="right"), minlength=n_bins) / len(cur)
    if missing_if_negative:
        p = np.append(p, ref_miss.mean())
        q = np.append(q, cur_miss.mean())
    return p, q


def psi(
    ref: pd.Series,
    cur: pd.Series,
    categorical: bool,
    bins: int = 10,
    missing_if_negative: bool = False,
) -> float:
    if categorical:
        p, q = categorical_shares(ref, cur)
    else:
        p, q = numeric_shares(ref.to_numpy(), cur.to_numpy(), bins, missing_if_negative)
    return psi_from_shares(p, q)


def ks_stat(ref: pd.Series, cur: pd.Series, missing_if_negative: bool = False) -> float:
    """Two-sample KS statistic on non-missing values (effect size, not a p-value)."""
    r, c = ref.to_numpy(float), cur.to_numpy(float)
    if missing_if_negative:
        r, c = r[r >= 0], c[c >= 0]
    return float(stats.ks_2samp(r, c).statistic)
