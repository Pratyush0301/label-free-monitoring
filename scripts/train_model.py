"""Milestone 3: train and calibrate the monitored models.

Run: python -I scripts/train_model.py [base|variant_v ...]   (default: all in config)

For each monitored model:
- tune a small HistGradientBoosting grid on months 0-1 -> month 2, refit on months 0-2;
- fit a logistic-regression comparison on months 0-2;
- calibrate both with Platt scaling on a random half of month 3;
- score the other half of month 3 (the monitor's reference period) and report metrics.
Months 4-7 are not read here.
"""

from __future__ import annotations

import sys
from functools import partial

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.frozen import FrozenEstimator
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import FunctionTransformer, make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from lfm.config import load_config, resolve
from lfm.data import find_files, load
from lfm.features import FeatureSpec, add_missing_indicators
from lfm.metrics import (
    bootstrap_ci,
    expected_calibration_error,
    rates_at_threshold,
    recall_at_fpr,
    threshold_at_fpr,
)

CFG = load_config()
LABEL, MONTH = CFG["data"]["label"], CFG["data"]["month"]
MCFG = CFG["model"]
FPR = CFG["metric"]["fpr_budget"]
SEED = CFG["seed"]
MISSING = CFG["features"]["missing_if_negative"]


def hgb(params: dict, **kw) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_iter=MCFG["max_iter"],
        early_stopping=True,
        validation_fraction=0.1,
        n_iter_no_change=30,
        categorical_features="from_dtype",
        random_state=SEED,
        **params,
        **kw,
    )


def logistic(spec: FeatureSpec):
    cats = list(spec.categories)
    num = [c for c in spec.columns if c not in cats] + [f"{c}_missing" for c in MISSING]
    pre = ColumnTransformer(
        [
            ("cat", OneHotEncoder(handle_unknown="ignore"), cats),
            ("num", StandardScaler(), num),
        ]
    )
    return make_pipeline(
        FunctionTransformer(partial(add_missing_indicators, cols=MISSING)),
        pre,
        LogisticRegression(max_iter=2000),
    )


def calibrate(model, x, y):
    return CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid").fit(x, y)


def evaluate(y: np.ndarray, p: np.ndarray, threshold: float) -> dict:
    n_boot = MCFG["bootstrap"]
    r = rates_at_threshold(y, p, threshold)
    rec_ci = bootstrap_ci(y, p, lambda a, b: recall_at_fpr(a, b, FPR), n_boot, SEED)
    auc_ci = bootstrap_ci(y, p, roc_auc_score, n_boot, SEED)
    return {
        "auc": roc_auc_score(y, p),
        "auc_ci": auc_ci,
        "recall_at_5fpr": recall_at_fpr(y, p, FPR),
        "recall_ci": rec_ci,
        "fixed_thr_recall": r["recall"],
        "fixed_thr_fpr": r["fpr"],
        "flag_rate": r["flag_rate"],
        "brier": brier_score_loss(y, p),
        "log_loss": log_loss(y, p),
        "ece": expected_calibration_error(y, p),
        "mean_pred": float(p.mean()),
        "fraud_rate": float(y.mean()),
    }


def reliability(y: np.ndarray, p: np.ndarray, bins: int = 10) -> pd.DataFrame:
    order = np.argsort(p)
    rows = []
    for i, idx in enumerate(np.array_split(order, bins)):
        rows.append(
            {"bin": i, "mean_pred": p[idx].mean(), "observed": y[idx].mean(), "n": len(idx)}
        )
    return pd.DataFrame(rows).set_index("bin")


def fmt(m: dict) -> list[str]:
    return [
        f"| AUC | {m['auc']:.4f} ({m['auc_ci'][0]:.4f}-{m['auc_ci'][1]:.4f}) |",
        f"| Recall at 5% FPR, threshold re-set on these labels | {m['recall_at_5fpr']:.3f} "
        f"({m['recall_ci'][0]:.3f}-{m['recall_ci'][1]:.3f}) |",
        f"| Recall at the frozen threshold | {m['fixed_thr_recall']:.3f} |",
        f"| FPR at the frozen threshold | {m['fixed_thr_fpr']:.4f} |",
        f"| Share flagged | {m['flag_rate']:.4f} |",
        f"| Mean predicted vs actual fraud rate | {m['mean_pred']:.4%} vs {m['fraud_rate']:.4%} |",
        f"| Brier score | {m['brier']:.5f} |",
        f"| Log loss | {m['log_loss']:.5f} |",
        f"| ECE (10 equal-count bins) | {m['ece']:.5f} |",
    ]


def train_one(name: str, file_key: str) -> None:
    files = find_files(resolve(CFG["paths"]["raw_dir"]), CFG["data"]["file_patterns"])
    df = load(files[file_key])
    df = df[df[MONTH] <= CFG["split"]["reference_month"]].reset_index(drop=True)
    spec = FeatureSpec.fit(df, exclude=[LABEL, MONTH, *MCFG["drop_features"]])
    train_months = CFG["split"]["train_months"]

    # 1. Tune on months 0-1, validate on month 2
    fit_m, val_m = train_months[:-1], train_months[-1]
    tr, va = df[df[MONTH].isin(fit_m)], df[df[MONTH] == val_m]
    grid_rows = []
    for params in MCFG["grid"]:
        m = hgb(params).fit(spec.transform(tr), tr[LABEL])
        p = m.predict_proba(spec.transform(va))[:, 1]
        grid_rows.append(
            {
                **params,
                "n_iter": m.n_iter_,
                "val_auc": roc_auc_score(va[LABEL], p),
                "val_recall_at_5fpr": recall_at_fpr(va[LABEL].to_numpy(), p, FPR),
            }
        )
        print(name, params, f"auc={grid_rows[-1]['val_auc']:.4f}")
    grid = pd.DataFrame(grid_rows)
    best = grid.sort_values(["val_recall_at_5fpr", "val_auc"], ascending=False).iloc[0]
    best_params = {k: best[k] for k in MCFG["grid"][0]}
    best_params["learning_rate"] = float(best_params["learning_rate"])
    best_params["max_leaf_nodes"] = int(best_params["max_leaf_nodes"])
    best_params["min_samples_leaf"] = int(best_params["min_samples_leaf"])

    # 2. Refit on months 0-2
    train = df[df[MONTH].isin(train_months)]
    x_train, y_train = spec.transform(train), train[LABEL].to_numpy()
    gbm = hgb(best_params).fit(x_train, y_train)
    lr = logistic(spec).fit(x_train, y_train)

    # 3. Split month 3: calibration half and reference half
    m3 = df[df[MONTH] == CFG["split"]["reference_month"]]
    rng = np.random.default_rng(SEED)
    is_cal = rng.random(len(m3)) < MCFG["calibration_share"]
    cal, ref = m3[is_cal], m3[~is_cal]
    x_cal, y_cal = spec.transform(cal), cal[LABEL].to_numpy()
    x_ref, y_ref = spec.transform(ref), ref[LABEL].to_numpy()

    results, saved = {}, {}
    for model_name, model in [("hgb", gbm), ("logistic", lr)]:
        raw_ref = model.predict_proba(x_ref)[:, 1]
        cal_model = calibrate(model, x_cal, y_cal)
        p_cal = cal_model.predict_proba(x_cal)[:, 1]
        # Frozen operating threshold: 5% FPR on the calibration half (labels known there)
        thr = threshold_at_fpr(y_cal, p_cal, FPR)
        p_ref = cal_model.predict_proba(x_ref)[:, 1]
        results[model_name] = {
            "calibrated": evaluate(y_ref, p_ref, thr),
            "uncalibrated_ece": expected_calibration_error(y_ref, raw_ref),
            "threshold": thr,
            "reliability": reliability(y_ref, p_ref),
        }
        saved[model_name] = {"model": cal_model, "threshold": thr}
        if model_name == "hgb":
            ref_scores = pd.DataFrame(
                {"row_id": ref.index, MONTH: ref[MONTH], "score": p_ref, LABEL: y_ref}
            )

    model_dir = resolve(MCFG["model_dir"])
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"spec": spec, "params": best_params, **saved["hgb"], "logistic": saved["logistic"]},
        model_dir / f"{name}.joblib",
    )
    proc = resolve(MCFG["processed_dir"])
    proc.mkdir(parents=True, exist_ok=True)
    ref_scores.to_parquet(proc / f"{name}_reference_scores.parquet", index=False)
    pd.Series(cal.index, name="row_id").to_frame().to_parquet(
        proc / f"{name}_calibration_rows.parquet", index=False
    )

    # Permutation importance on the reference half: drop in AUC when one feature is shuffled
    imp = {}
    base_auc = roc_auc_score(y_ref, saved["hgb"]["model"].predict_proba(x_ref)[:, 1])
    for c in spec.columns:
        xs = x_ref.copy()
        xs[c] = xs[c].sample(frac=1, random_state=SEED).to_numpy()
        imp[c] = base_auc - roc_auc_score(y_ref, saved["hgb"]["model"].predict_proba(xs)[:, 1])
    imp = pd.Series(imp).sort_values(ascending=False)

    g, lg = results["hgb"], results["logistic"]
    lines = [
        f"# Monitored model: {name} (milestone 3)",
        "",
        f"Data file: `{files[file_key].name}`. Trained on months {train_months}; month 3 split "
        f"at random into calibration ({is_cal.sum():,} rows, {int(y_cal.sum())} frauds) and "
        f"reference ({(~is_cal).sum():,} rows, {int(y_ref.sum())} frauds). "
        f"{len(spec.columns)} features; dropped {MCFG['drop_features']}.",
        "",
        "## Grid (fit months 0-1, validate month 2)",
        "",
        grid.to_string(index=False, float_format=lambda v: f"{v:.4f}"),
        "",
        f"Chosen: `{best_params}`; refit on months 0-2 stopped at {gbm.n_iter_} iterations.",
        "",
        "## Reference-period performance (month 3, reference half; 95% bootstrap CI)",
        "",
        "Threshold frozen at 5% FPR on the calibration half: "
        f"HGB {g['threshold']:.4f}, logistic {lg['threshold']:.4f}.",
        "",
        "### HistGradientBoosting (monitored model)",
        "",
        "| Metric | Value |",
        "|---|---|",
        *fmt(g["calibrated"]),
        f"| ECE before calibration | {g['uncalibrated_ece']:.5f} |",
        "",
        "### Logistic regression (comparison)",
        "",
        "| Metric | Value |",
        "|---|---|",
        *fmt(lg["calibrated"]),
        f"| ECE before calibration | {lg['uncalibrated_ece']:.5f} |",
        "",
        "## Reliability of the monitored model (reference half, 10 equal-count bins)",
        "",
        g["reliability"].to_string(float_format=lambda v: f"{v:.5f}"),
        "",
        "## Top 12 features: drop in reference AUC when shuffled",
        "",
        imp.head(12).to_string(float_format=lambda v: f"{v:.4f}"),
        "",
    ]
    out = resolve(f"reports/03_model_{name}.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}")


def main(argv: list[str]) -> int:
    names = argv or list(MCFG["monitored"])
    for name in names:
        train_one(name, MCFG["monitored"][name])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
