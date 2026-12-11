import numpy as np
import pandas as pd
import pytest

from lfm.monitor import (
    PsiProfile,
    apply_alerts,
    domain_auc,
    expected_rates,
    expected_recall_at_fpr,
    fit_thresholds,
    retrain_decision,
)


def test_expected_rates_match_truth_on_average_when_calibrated():
    rng = np.random.default_rng(0)
    q = rng.beta(0.5, 40, 200_000)
    y = rng.random(len(q)) < q
    flag = q > np.quantile(q, 0.95)
    est = expected_rates(q, flag)
    assert est["recall"] == pytest.approx(flag[y].mean(), abs=0.01)
    assert est["fpr"] == pytest.approx(flag[~y].mean(), abs=0.002)


def test_expected_recall_at_fpr_perfect_scores():
    q = np.r_[np.ones(10), np.zeros(990)]
    assert expected_recall_at_fpr(q, q, 0.05) == 1.0


def test_psi_profile_zero_on_reference_and_catches_missing():
    rng = np.random.default_rng(1)
    ref = pd.Series(rng.normal(size=5000))
    prof = PsiProfile(ref, categorical=False)
    assert prof.psi(ref) == pytest.approx(0.0)
    assert prof.psi(pd.Series(np.full(5000, np.nan))) > 1


def test_psi_profile_categorical_unseen_goes_to_other_bin():
    prof = PsiProfile(pd.Series(["a", "b"] * 50), categorical=True)
    assert prof.shares(pd.Series(["c"] * 10))[-1] == pytest.approx(1.0)


def test_domain_auc_near_half_for_same_distribution():
    rng = np.random.default_rng(2)
    a = pd.DataFrame({"x": rng.normal(size=3000)})
    b = pd.DataFrame({"x": rng.normal(size=3000)})
    c = pd.DataFrame({"x": rng.normal(1.0, 1, size=3000)})
    assert abs(domain_auc(a, b, 0) - 0.5) < 0.05
    assert domain_auc(a, c, 0) > 0.7


def test_thresholds_respect_false_alarm_budget_on_fresh_null():
    rng = np.random.default_rng(3)
    cols = [
        "cbpe_recall_drop",
        "em_recall_drop",
        "flag_rate_change",
        "score_psi",
        "domain_auc",
        "max_feature_psi",
        "dq_max_missing_increase",
        "dq_max_out_of_range",
        "dq_max_unseen",
    ]

    def null(n):
        d = pd.DataFrame(rng.normal(size=(n, len(cols))), columns=cols)
        d["dq_constant_cols"] = 0
        d["n_features_psi_gt_0_2"] = 0
        return d

    thr = fit_thresholds(null(20_000), alpha_per_stat=0.01)
    fresh = apply_alerts(null(20_000), thr)
    assert fresh["alert_cbpe_recall_drop"].mean() == pytest.approx(0.01, abs=0.003)
    assert fresh["alert_any"].mean() <= 0.01 * len(cols) + 0.01


def test_retrain_decision():
    go, saving = retrain_decision(0.40, 0.55, 1000, 500, 20_000)
    assert go and saving == pytest.approx(0.15 * 1000 * 500 - 20_000)
    assert not retrain_decision(0.55, 0.55, 1000, 500, 20_000)[0]


def test_textbook_tests_handle_all_missing_categorical():
    from lfm.monitor import Monitor

    m = Monitor.__new__(Monitor)
    ref = pd.DataFrame({"c": ["a", "b"] * 500, "x": np.arange(1000.0)})
    m.features, m.cat, m.ref_raw = ["c", "x"], {"c": True, "x": False}, ref
    cur = ref.copy()
    cur["c"] = np.nan
    assert m._textbook_tests(cur) == 1
