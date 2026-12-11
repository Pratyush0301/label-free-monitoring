"""Business metric: fraud caught within a fixed review budget (false-positive rate)."""

from __future__ import annotations

import numpy as np


def threshold_at_fpr(y: np.ndarray, score: np.ndarray, fpr: float) -> float:
    """Score threshold that flags `fpr` of the negatives (flag = score > threshold)."""
    neg = np.asarray(score)[np.asarray(y) == 0]
    return float(np.quantile(neg, 1 - fpr))


def rates_at_threshold(y: np.ndarray, score: np.ndarray, threshold: float) -> dict[str, float]:
    y = np.asarray(y)
    flag = np.asarray(score) > threshold
    pos = y == 1
    return {
        "recall": float(flag[pos].mean()) if pos.any() else float("nan"),
        "fpr": float(flag[~pos].mean()) if (~pos).any() else float("nan"),
        "flag_rate": float(flag.mean()),
    }


def recall_at_fpr(y: np.ndarray, score: np.ndarray, fpr: float) -> float:
    """Recall when the threshold is re-set on these labels (oracle; needs labels)."""
    return rates_at_threshold(y, score, threshold_at_fpr(y, score, fpr))["recall"]


def expected_calibration_error(y: np.ndarray, prob: np.ndarray, bins: int = 10) -> float:
    """ECE with equal-count bins (scores are very skewed, so equal-width bins are mostly empty)."""
    y, prob = np.asarray(y, float), np.asarray(prob, float)
    order = np.argsort(prob)
    ece = 0.0
    for idx in np.array_split(order, bins):
        ece += len(idx) / len(y) * abs(prob[idx].mean() - y[idx].mean())
    return float(ece)


def bootstrap_ci(
    y: np.ndarray,
    score: np.ndarray,
    stat,
    n: int = 500,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    y, score = np.asarray(y), np.asarray(score)
    vals = []
    for _ in range(n):
        idx = rng.integers(0, len(y), len(y))
        vals.append(stat(y[idx], score[idx]))
    lo, hi = np.quantile(vals, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(lo), float(hi)
