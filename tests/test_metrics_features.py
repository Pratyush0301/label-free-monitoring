import numpy as np
import pandas as pd
import pytest

from lfm.features import FeatureSpec, add_missing_indicators
from lfm.metrics import (
    expected_calibration_error,
    rates_at_threshold,
    recall_at_fpr,
    threshold_at_fpr,
)


def test_threshold_flags_requested_share_of_negatives():
    rng = np.random.default_rng(0)
    y = np.r_[np.zeros(10_000), np.ones(100)]
    s = np.r_[rng.random(10_000), rng.random(100) + 0.5]
    t = threshold_at_fpr(y, s, 0.05)
    assert rates_at_threshold(y, s, t)["fpr"] == pytest.approx(0.05, abs=0.002)


def test_recall_perfect_separation():
    y = np.array([0] * 100 + [1] * 10)
    s = np.r_[np.linspace(0, 0.5, 100), np.full(10, 0.9)]
    assert recall_at_fpr(y, s, 0.05) == 1.0


def test_ece_zero_when_calibrated_by_construction():
    p = np.repeat([0.1, 0.5], 1000)
    y = np.r_[np.r_[np.ones(100), np.zeros(900)], np.r_[np.ones(500), np.zeros(500)]]
    assert expected_calibration_error(y, p, bins=2) == pytest.approx(0.0)


def test_feature_spec_unseen_category_becomes_missing():
    train = pd.DataFrame({"a": ["x", "y"], "b": [1.0, 2.0], "label": [0, 1]})
    spec = FeatureSpec.fit(train, exclude=["label"])
    out = spec.transform(pd.DataFrame({"a": ["z"], "b": [3.0], "label": [0]}))
    assert list(out.columns) == ["a", "b"]
    assert out["a"].isna().all()
    assert spec.categories == {"a": ["x", "y"]}


def test_missing_indicators():
    x = add_missing_indicators(pd.DataFrame({"m": [-1, 5]}), ["m", "absent"])
    assert x["m_missing"].tolist() == [1.0, 0.0]
    assert "absent_missing" not in x
