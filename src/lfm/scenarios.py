"""Scenarios: changes applied to the replay months from an onset month on.

Every scenario except `none` is injected by this project and must be labelled
as injected in results. Scenarios work on the original rows in memory; the
modified data is never written to disk (the data licence forbids derivatives).

Kinds
- none:        no change (natural month-to-month change only)
- covariate:   resample so a segment is over-represented (P(x) changes, P(y|x) does not)
- prevalence:  resample to multiply the fraud rate (P(y) changes, P(x|y) does not)
- concept:     shuffle labels inside a segment (P(x) and the segment's fraud rate unchanged,
               but the features no longer explain fraud there)
- missing / constant / scale: data-quality faults on one column
"""

from __future__ import annotations

import zlib

import numpy as np
import pandas as pd

INJECTED_KINDS = {"covariate", "prevalence", "concept", "missing", "constant", "scale"}


def scenario_rng(seed: int, name: str, month: int) -> np.random.Generator:
    return np.random.default_rng([seed, zlib.crc32(name.encode()), month])


def segment_mask(df: pd.DataFrame, seg: dict) -> pd.Series:
    col, op, value = seg["column"], seg.get("op", "=="), seg["value"]
    s = df[col]
    if op == "==":
        return s == value
    if op == ">=":
        return s >= value
    if op == "<=":
        return s <= value
    if op == "in":
        return s.isin(value)
    raise ValueError(f"Unknown op {op}")


def _covariate(df, p, label, rng):
    w = np.where(segment_mask(df, p["segment"]), p["weight"], 1.0)
    n = int(len(df) * p.get("sample_frac", 0.5))
    idx = rng.choice(len(df), n, replace=False, p=w / w.sum())
    return df.iloc[np.sort(idx)]


def _prevalence(df, p, label, rng):
    pos, neg = df[df[label] == 1], df[df[label] == 0]
    r = len(pos) / len(df)
    target = r * p["factor"]
    if target >= r:  # keep all frauds, drop non-frauds
        n_neg = int(round(len(pos) * (1 - target) / target))
        neg = neg.iloc[np.sort(rng.choice(len(neg), n_neg, replace=False))]
    else:  # keep all non-frauds, drop frauds
        n_pos = int(round(len(neg) * target / (1 - target)))
        pos = pos.iloc[np.sort(rng.choice(len(pos), n_pos, replace=False))]
    return pd.concat([pos, neg]).sort_index()


def _concept(df, p, label, rng):
    df = df.copy()
    idx = np.flatnonzero(segment_mask(df, p["segment"]).to_numpy())
    idx = idx[rng.random(len(idx)) < p.get("share", 1.0)]
    col = df.columns.get_loc(label)
    df.iloc[idx, col] = rng.permutation(df.iloc[idx, col].to_numpy())
    return df


def _missing(df, p, label, rng):
    df = df.copy()
    df[p["column"]] = np.nan if not pd.api.types.is_numeric_dtype(df[p["column"]]) else -1
    return df


def _constant(df, p, label, rng):
    df = df.copy()
    df[p["column"]] = p["value"]
    return df


def _scale(df, p, label, rng):
    df = df.copy()
    c = p["column"]
    ok = df[c] >= 0  # leave missing codes alone
    df.loc[ok, c] = df.loc[ok, c] * p["factor"]
    return df


_KINDS = {
    "covariate": _covariate,
    "prevalence": _prevalence,
    "concept": _concept,
    "missing": _missing,
    "constant": _constant,
    "scale": _scale,
}


def apply_scenario(
    df: pd.DataFrame,
    name: str,
    spec: dict,
    label: str,
    onset_month: int,
    seed: int,
    month_col: str = "month",
) -> pd.DataFrame:
    """Apply the scenario month by month from onset_month on; earlier months are untouched."""
    kind = spec["kind"]
    if kind == "none":
        return df
    fn = _KINDS[kind]
    parts = []
    for m, part in df.groupby(month_col, sort=True):
        if m >= onset_month:
            part = fn(part, spec, label, scenario_rng(seed, name, int(m)))
        parts.append(part)
    return pd.concat(parts)
