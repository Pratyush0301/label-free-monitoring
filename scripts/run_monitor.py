"""Milestone 5: fit alert thresholds on no-change chunks, then monitor each scenario stream.

Run: python -I scripts/run_monitor.py [dev|final]     (default dev; final = milestone 7, once)

Outputs
- data/processed/monitor/{phase}_{model}.parquet: one row per chunk (label-free statistics,
  alerts, and truth_* columns added only after the run from released labels)
- reports/05_monitor_{model}.md and reports/05_thresholds_{model}.json
"""

from __future__ import annotations

import json
import sys
import time

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from lfm.config import load_config, resolve
from lfm.metrics import expected_calibration_error, rates_at_threshold, recall_at_fpr
from lfm.monitor import (
    ALERT_STATS,
    FAMILIES,
    ErrorModel,
    Monitor,
    apply_alerts,
    expected_rates,
    fit_thresholds,
)
from lfm.pipeline import is_injected, load_bundle, make_stream, month3_rows

CFG = load_config()
LABEL, MONTH = CFG["data"]["label"], CFG["data"]["month"]
MON = CFG["monitor"]
FPR = CFG["metric"]["fpr_budget"]
SEED = CFG["seed"]
CHUNK = CFG["replay"]["chunk_size"]


def make_monitor(bundle, em, ref: pd.DataFrame) -> Monitor:
    return Monitor(
        bundle,
        em,
        ref.drop(columns=[LABEL]),
        CFG["features"]["missing_if_negative"],
        FPR,
        CFG["features"]["psi_bins"],
        CFG["features"]["max_categorical_levels"],
        MON["domain_ref_size"],
        SEED,
    )


def truth(y: np.ndarray, s: np.ndarray, thr: float) -> dict:
    r = rates_at_threshold(y, s, thr)
    return {
        "truth_recall": r["recall"],
        "truth_fpr": r["fpr"],
        "truth_recall_at_5fpr": recall_at_fpr(y, s, FPR),
        "truth_fraud_rate": float(y.mean()),
        "truth_auc": float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else np.nan,
        "truth_frauds": int(y.sum()),
    }


def run_model(model_name: str, phase: str) -> None:
    t0 = time.time()
    bundle = load_bundle(model_name)
    ref, cal = month3_rows(model_name, "reference"), month3_rows(model_name, "calibration")
    y_ref, y_cal = ref[LABEL].to_numpy(), cal[LABEL].to_numpy()

    # Error model trained on the calibration half; checked on the reference half
    em = ErrorModel(bundle.spec, SEED).fit(cal, bundle.score(cal), y_cal)
    s_ref = bundle.score(ref)
    q_ref = em.predict(ref, s_ref)
    flag_ref = s_ref > bundle.threshold
    ref_check = {
        "realised recall (frozen threshold)": rates_at_threshold(y_ref, s_ref, bundle.threshold)[
            "recall"
        ],
        "CBPE estimate": expected_rates(s_ref, flag_ref)["recall"],
        "error-model estimate": expected_rates(q_ref, flag_ref)["recall"],
        "error-model AUC": roc_auc_score(y_ref, q_ref),
        "error-model ECE": expected_calibration_error(y_ref, q_ref),
        "primary-model ECE": expected_calibration_error(y_ref, s_ref),
    }

    # No-change chunks: drawn from the reference half, judged against the calibration half
    null_mon = make_monitor(bundle, em, cal)
    rng = np.random.default_rng([SEED, 5])
    feats_ref = ref.drop(columns=[LABEL])
    null_rows = []
    for k in range(MON["null_chunks"]):
        idx = rng.choice(len(feats_ref), CHUNK, replace=False)
        st = null_mon.stats(
            feats_ref.iloc[idx], with_domain=k < MON["null_domain_chunks"], with_tests=False
        )
        null_rows.append({k2: v for k2, v in st.items() if not k2.startswith("psi__")})
    null = pd.DataFrame(null_rows)
    fit_part, val_part = null.iloc[::2], null.iloc[1::2]
    alpha = MON["false_alarm_rate_per_chunk"] / len(ALERT_STATS)
    thr = fit_thresholds(fit_part, alpha)
    val = apply_alerts(val_part, thr)
    print(f"{model_name}: null done in {time.time() - t0:.0f}s")

    # Scenario streams
    mon = make_monitor(bundle, em, ref)
    all_rows = []
    runs = CFG["final"]["runs"] if phase == "final" else CFG["scenarios"]["runs"]
    for sc in runs[model_name]:
        stream = make_stream(model_name, sc, phase)
        rows = []
        for chunk in stream.chunks():
            st = mon.stats(chunk.data)
            st |= {"scenario": sc, "chunk_id": chunk.chunk_id, "month": chunk.month}
            rows.append(st)
        df = apply_alerts(pd.DataFrame(rows), thr)
        # Grading happens after the run, once every label has been released
        end = max(df["month"]) + stream.labels.delay
        labels = stream.labels.get(as_of_month=end)["label"]
        tr = []
        for chunk in stream.chunks():
            s = bundle.score(chunk.data)
            tr.append(truth(labels.loc[chunk.data.index].to_numpy(), s, bundle.threshold))
        df = pd.concat([df, pd.DataFrame(tr)], axis=1)
        df["source"] = "injected" if is_injected(sc) else "real"
        all_rows.append(df)
        print(f"{model_name}: {sc} done ({len(df)} chunks) at {time.time() - t0:.0f}s")
    res = pd.concat(all_rows, ignore_index=True)

    out_dir = resolve(MON["output_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    res.to_parquet(out_dir / f"{phase}_{model_name}.parquet", index=False)
    null.to_parquet(out_dir / f"null_{model_name}.parquet", index=False)
    resolve(f"reports/05_thresholds_{model_name}.json").write_text(
        json.dumps({"alpha_per_stat": alpha, "thresholds": thr}, indent=2), encoding="utf-8"
    )
    write_report(model_name, phase, ref_check, null, fit_part, val, thr, alpha, res)


def write_report(model_name, phase, ref_check, null, fit_part, val, thr, alpha, res):
    f4 = lambda v: f"{v:.4f}"  # noqa: E731
    thr_tbl = pd.DataFrame(
        {
            "null_median": fit_part[ALERT_STATS].median(),
            "threshold": pd.Series(thr),
            "false_alarm_rate_fresh_null": val[[f"alert_{s}" for s in ALERT_STATS]]
            .mean()
            .set_axis(ALERT_STATS),
        }
    )
    fam_rates = val[[f"alert_{f}" for f in FAMILIES] + ["alert_any"]].mean()
    psi_base = val["baseline_psi_gt_0_2"].mean()

    later = res[res["month"] == res["month"].max()]
    summ = later.groupby("scenario", sort=False).agg(
        source=("source", "first"),
        chunks=("n", "size"),
        truth_recall=("truth_recall", "mean"),
        cbpe_recall=("cbpe_recall", "mean"),
        em_recall=("em_recall", "mean"),
        truth_r5=("truth_recall_at_5fpr", "mean"),
        cbpe_r5=("cbpe_recall_at_5fpr", "mean"),
        em_r5=("em_recall_at_5fpr", "mean"),
        **{f"alert_{f}": (f"alert_{f}", "mean") for f in [*FAMILIES, "any"]},
        baseline_psi=("baseline_psi_gt_0_2", "mean"),
        baseline_tests=("baseline_any_test", "mean"),
    )
    first = res[res["month"] == res["month"].min()]
    clean = first.groupby("scenario", sort=False)[
        ["truth_recall", "cbpe_recall", "em_recall", "alert_any", "alert_performance"]
    ].mean()

    suffix = "" if phase == "dev" else f"_{phase}"
    lines = [
        f"# Monitor: {model_name} (milestone 5, {phase} phase)",
        "",
        "## Estimators on the reference half of month 3 (labels known)",
        "",
        *[f"- {k}: {v:.4f}" for k, v in ref_check.items()],
        "",
        "## Alert thresholds from no-change chunks",
        "",
        f"{len(null)} random {CHUNK:,}-row chunks from the reference half, judged against "
        f"the calibration half (domain classifier on {null['domain_auc'].notna().sum()}). "
        f"Even-numbered chunks fit the thresholds, odd-numbered ones check them. Budget "
        f"{MON['false_alarm_rate_per_chunk']:.0%} per chunk across "
        f"{len(ALERT_STATS)} statistics, so alpha = {alpha:.4f} each.",
        "",
        thr_tbl.to_string(float_format=f4),
        "",
        "Share of fresh no-change chunks raising each alert family:",
        "",
        fam_rates.to_string(float_format=f4),
        "",
        f"Textbook baseline (any feature PSI > 0.2) on the same chunks: {psi_base:.4f}",
        "",
        f"## Month {first['month'].min()}: no injected change yet (means over chunks)",
        "",
        clean.to_string(float_format=f4),
        "",
        f"## Month {later['month'].max()}: after onset (means over chunks)",
        "",
        "`*_recall` = recall at the frozen threshold, `*_r5` = recall at 5% FPR; "
        "`alert_*` = share of chunks alerting; `baseline_*` = textbook rules "
        "(any feature PSI > 0.2; any per-feature KS/chi-square p < 0.05).",
        "",
        summ.to_string(float_format=f4),
        "",
        "Full per-chunk results: "
        f"`{MON['output_dir']}/{phase}_{model_name}.parquet` (not committed).",
        "",
    ]
    resolve(f"reports/05_monitor_{model_name}{suffix}.md").write_text(
        "\n".join(lines), encoding="utf-8"
    )


def main(argv: list[str]) -> int:
    phase = argv[0] if argv else "dev"
    if phase == "final":
        lock = resolve(CFG["final"]["lock_file"])
        if lock.exists():
            print(f"Final run already done ({lock.read_text().strip()}); refusing to repeat it.")
            return 1
        lock.write_text(f"final monitor run started {time.strftime('%Y-%m-%d %H:%M')}\n")
    for model_name in CFG["scenarios"]["runs"]:
        if phase == "dev_onset4" and model_name != "base":
            continue  # only the base model has injected scenarios
        run_model(model_name, phase)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
