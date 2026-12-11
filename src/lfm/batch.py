"""Batch monitoring job: monitor every logged request not yet monitored, store the results.

Uses the rule fixed in milestone 6: alert when the CBPE recall estimate drops more than the
tolerance below its reference value, or on a hard data fault. Reads no labels.
"""

from __future__ import annotations

import pandas as pd

from lfm.evaluation import hard_dq
from lfm.store import Store


def alert_rule(df: pd.DataFrame, tolerance: float, hard: dict) -> pd.DataFrame:
    df = df.copy()
    df["hard_dq"] = hard_dq(df, hard["missing_jump"], hard["unseen_share"])
    df["alert"] = (df["cbpe_recall_drop"] > tolerance) | df["hard_dq"]
    return df


def run_batch(
    store: Store, model: str, monitor, tolerance: float, hard: dict, with_domain: bool = False
) -> pd.DataFrame:
    rows = []
    for rid in store.unmonitored_requests(model):
        raw = store.request_inputs(rid)
        month = int(raw["month"].iloc[0])
        feats = raw.drop(columns=["request_id", "model", "month"])
        st = monitor.stats(feats, with_domain=with_domain, with_tests=False)
        st = {k: v for k, v in st.items() if not k.startswith("psi__")}
        rows.append({"model": model, "request_id": rid, "month": month, **st})
    if not rows:
        return pd.DataFrame()
    df = alert_rule(pd.DataFrame(rows), tolerance, hard)
    store.add_chunk_summaries(df)
    return df
