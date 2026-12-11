"""Grading the monitor once labels are in.

Ground truth is judged per scenario-month (about 1,000+ frauds), not per chunk: a 10k-row
chunk holds only about 115 frauds, so its realised recall has a standard error near 0.05
and would make a noisy yardstick.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lfm.monitor import expected_rates


def add_combined(df: pd.DataFrame) -> pd.DataFrame:
    """Average of the two estimators, and how much they disagree."""
    df = df.copy()
    df["comb_recall"] = (df["cbpe_recall"] + df["em_recall"]) / 2
    df["comb_recall_drop"] = (df["cbpe_recall_drop"] + df["em_recall_drop"]) / 2
    df["est_disagreement"] = (df["cbpe_recall"] - df["em_recall"]).abs()
    df["chunk_pos"] = df.groupby(["scenario", "month"])["chunk_id"].rank(method="first") - 1
    return df


def month_table(df: pd.DataFrame, ref_recall: float, tol: float) -> pd.DataFrame:
    """Per scenario-month: truth, estimates, errors and whether performance really dropped."""
    g = df.groupby(["scenario", "month"], sort=False)
    t = g.agg(
        source=("source", "first"),
        chunks=("n", "size"),
        frauds=("truth_frauds", "sum"),
        truth=("truth_recall", "mean"),
        cbpe=("cbpe_recall", "mean"),
        em=("em_recall", "mean"),
        comb=("comb_recall", "mean"),
    )
    for e in ["cbpe", "em", "comb"]:
        t[f"{e}_err"] = t[e] - t["truth"]
    t["const_err"] = ref_recall - t["truth"]  # baseline: assume reference performance
    t["true_drop"] = ref_recall - t["truth"]
    t["degraded"] = t["true_drop"] > tol
    return t


def hard_dq(df: pd.DataFrame, missing_jump=0.5, unseen=0.05) -> pd.Series:
    """Unambiguous data faults: a column turned constant, mostly missing, or new categories."""
    return (
        (df["dq_constant_cols"] > 0)
        | (df["dq_max_missing_increase"] > missing_jump)
        | (df["dq_max_unseen"] > unseen)
    )


def rule_metrics(
    df: pd.DataFrame, alert: pd.Series, months: pd.DataFrame, include: pd.Series
) -> dict:
    """Chunk-level alert quality against the month-level truth.

    include: which scenario-months to grade (drops duplicate copies of untouched months).
    """
    d = df.assign(alert=alert.to_numpy())
    d = d.join(months[["degraded"]], on=["scenario", "month"])
    d = d[d.set_index(["scenario", "month"]).index.isin(include[include].index)]
    deg, ok = d[d["degraded"]], d[~d["degraded"]]
    first = (
        deg[deg["alert"]].groupby(["scenario", "month"])["chunk_pos"].min()
        if len(deg)
        else pd.Series(dtype=float)
    )
    n_deg_months = deg.groupby(["scenario", "month"]).ngroups
    return {
        "degraded_months": n_deg_months,
        "months_detected": len(first),
        "chunk_sensitivity": deg["alert"].mean() if len(deg) else np.nan,
        "ok_months": ok.groupby(["scenario", "month"]).ngroups,
        "chunk_false_alarm": ok["alert"].mean() if len(ok) else np.nan,
        "median_delay_chunks": float(first.median()) if len(first) else np.nan,
    }


def bootstrap_mean_ci(v: np.ndarray, n=1000, seed=0, level=0.95) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    v = np.asarray(v, float)
    means = rng.choice(v, (n, len(v)), replace=True).mean(axis=1)
    lo, hi = np.quantile(means, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(lo), float(hi)


def threshold_for_expected_fpr(score: np.ndarray, q: np.ndarray, fpr: float) -> float:
    """Label-free threshold reset: the score cut at which the *expected* FPR equals `fpr`."""
    order = np.argsort(-np.asarray(score))
    s, qo = np.asarray(score)[order], np.asarray(q, float)[order]
    cfp = np.cumsum(1 - qo) / (1 - qo).sum()
    k = int(np.searchsorted(cfp, fpr, side="right"))
    return float(s[k]) if k < len(s) else float(s[-1])


def policy_outcome(y: np.ndarray, score: np.ndarray, threshold: float) -> dict:
    flag = score > threshold
    return {
        "missed": int((~flag & (y == 1)).sum()),
        "false_pos": int((flag & (y == 0)).sum()),
        "caught": int((flag & (y == 1)).sum()),
    }


def expected_recall(q: np.ndarray, score: np.ndarray, threshold: float) -> float:
    return expected_rates(q, score > threshold)["recall"]
