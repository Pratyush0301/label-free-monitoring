"""Retraining with released labels only.

At the start of month m, labels exist for months <= m - delay. The retrained model is fit
on months <= m - delay - 1 and calibrated (Platt) on month m - delay, which also sets
the 5% FPR threshold, with the same hyperparameters as the original model.
"""

from __future__ import annotations

import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.frozen import FrozenEstimator

from lfm.features import FeatureSpec
from lfm.metrics import threshold_at_fpr


def retrain_months(m: int, delay: int) -> tuple[list[int], int]:
    """(training months, calibration month) usable at the start of month m."""
    cal = m - delay
    return list(range(0, cal)), cal


def fit_bundle_parts(
    df: pd.DataFrame,
    label: str,
    month_col: str,
    exclude: list[str],
    params: dict,
    train_months: list[int],
    cal_month: int,
    fpr: float,
    seed: int,
    max_iter: int = 1000,
):
    """Returns (spec, calibrated model, threshold)."""
    train = df[df[month_col].isin(train_months)]
    cal = df[df[month_col] == cal_month]
    spec = FeatureSpec.fit(train, exclude=[label, month_col, *exclude])
    clf = HistGradientBoostingClassifier(
        max_iter=max_iter,
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=30,
        categorical_features="from_dtype",
        random_state=seed,
        **params,
    ).fit(spec.transform(train), train[label])
    model = CalibratedClassifierCV(FrozenEstimator(clf), method="sigmoid").fit(
        spec.transform(cal), cal[label]
    )
    p = model.predict_proba(spec.transform(cal))[:, 1]
    return spec, model, threshold_at_fpr(cal[label].to_numpy(), p, fpr)
