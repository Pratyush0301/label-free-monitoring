import numpy as np
import pandas as pd
import pytest

from lfm.evaluation import (
    add_combined,
    hard_dq,
    month_table,
    policy_outcome,
    rule_metrics,
    threshold_for_expected_fpr,
)


def chunks():
    rows = []
    for sc, month, truth, est in [
        ("a", 4, 0.60, 0.58),
        ("a", 5, 0.40, 0.45),
        ("b", 4, 0.60, 0.58),
        ("b", 5, 0.58, 0.57),
    ]:
        for i in range(4):
            rows.append(
                {
                    "scenario": sc,
                    "month": month,
                    "chunk_id": month * 10 + i,
                    "n": 100,
                    "source": "real",
                    "truth_frauds": 10,
                    "truth_recall": truth,
                    "cbpe_recall": est,
                    "em_recall": est,
                    "cbpe_recall_drop": 0.55 - est,
                    "em_recall_drop": 0.55 - est,
                    "dq_constant_cols": 0,
                    "dq_max_missing_increase": 0.0,
                    "dq_max_unseen": 0.0,
                }
            )
    return add_combined(pd.DataFrame(rows))


def test_month_table_marks_degradation_from_truth():
    t = month_table(chunks(), ref_recall=0.55, tol=0.05)
    assert t.loc[("a", 5), "degraded"]
    assert not t.loc[("b", 5), "degraded"]
    assert t.loc[("a", 5), "comb_err"] == pytest.approx(0.05)


def test_rule_metrics_counts_detection_and_false_alarms():
    df = chunks()
    t = month_table(df, 0.55, 0.05)
    alert = df["comb_recall_drop"] > 0.05
    include = pd.Series(True, index=t.index)
    m = rule_metrics(df, alert, t, include)
    assert m["degraded_months"] == 1 and m["months_detected"] == 1
    assert m["chunk_sensitivity"] == 1.0
    assert m["chunk_false_alarm"] == 0.0
    assert m["median_delay_chunks"] == 0.0


def test_hard_dq():
    df = chunks()
    df.loc[0, "dq_constant_cols"] = 1
    assert hard_dq(df).sum() == 1


def test_threshold_for_expected_fpr_with_calibrated_probs():
    rng = np.random.default_rng(0)
    q = rng.beta(0.5, 40, 200_000)
    y = rng.random(len(q)) < q
    t = threshold_for_expected_fpr(q, q, 0.05)
    assert (q[~y] > t).mean() == pytest.approx(0.05, abs=0.003)


def test_policy_outcome():
    y = np.array([1, 1, 0, 0])
    s = np.array([0.9, 0.1, 0.8, 0.2])
    assert policy_outcome(y, s, 0.5) == {"missed": 1, "false_pos": 1, "caught": 1}
