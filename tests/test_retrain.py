import numpy as np
import pandas as pd
import pytest

from lfm.retrain import fit_bundle_parts, retrain_months


def test_retrain_months_respects_label_delay():
    train, cal = retrain_months(6, delay=2)
    assert cal == 4 and train == [0, 1, 2, 3]
    assert max(train + [cal]) + 2 <= 6


def test_fit_bundle_parts_threshold_hits_fpr_on_calibration_month():
    rng = np.random.default_rng(0)
    n = 6000
    df = pd.DataFrame(
        {
            "month": rng.integers(0, 3, n),
            "x": rng.normal(size=n),
            "cat": rng.choice(["a", "b"], n),
        }
    )
    df["y"] = (rng.random(n) < 1 / (1 + np.exp(-(2 * df["x"] - 3)))).astype(int)
    spec, model, thr = fit_bundle_parts(
        df, "y", "month", [], {"learning_rate": 0.1}, [0, 1], 2, 0.05, 0, max_iter=50
    )
    cal = df[df.month == 2]
    p = model.predict_proba(spec.transform(cal))[:, 1]
    assert (p[cal.y == 0] > thr).mean() == pytest.approx(0.05, abs=0.01)
    assert spec.columns == ["x", "cat"]
