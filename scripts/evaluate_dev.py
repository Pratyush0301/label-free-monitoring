"""Milestone 6: grade the monitor on the development months (4-5) and pick the alert rules.

Run: python -I scripts/evaluate_dev.py   (after run_monitor.py dev and dev_onset4)
Writes reports/06_dev_evaluation.md. Months 6-7 are not read.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd

from lfm.config import load_config, resolve
from lfm.evaluation import (
    add_combined,
    bootstrap_mean_ci,
    hard_dq,
    month_table,
    policy_outcome,
    rule_metrics,
    threshold_for_expected_fpr,
)
from lfm.metrics import rates_at_threshold
from lfm.monitor import expected_rates, retrain_decision
from lfm.pipeline import fit_error_model, load_bundle, make_stream

CFG = load_config()
EV = CFG["evaluation"]
FPR = CFG["metric"]["fpr_budget"]
TOL = EV["tolerance"]
OUT = resolve(CFG["monitor"]["output_dir"])
RUNS = [("base", "dev"), ("base", "dev_onset4"), ("variant_v", "dev")]
f4 = lambda v: f"{v:.4f}"  # noqa: E731


def ref_recall(model: str) -> float:
    r = pd.read_parquet(
        resolve(CFG["model"]["processed_dir"]) / f"{model}_reference_scores.parquet"
    )
    return rates_at_threshold(r["fraud_bool"], r["score"], load_bundle(model).threshold)["recall"]


def load_runs() -> tuple[pd.DataFrame, pd.DataFrame]:
    chunks, months = [], []
    for model, phase in RUNS:
        df = add_combined(pd.read_parquet(OUT / f"{phase}_{model}.parquet"))
        rr = ref_recall(model)
        mt = month_table(df, rr, TOL)
        run = f"{model}/{phase}"
        # Grade each distinct month once: untouched copies of month 4 and the natural run
        # repeated in the onset-4 phase are dropped.
        keep = pd.Series(True, index=mt.index)
        for sc, m in mt.index:
            if phase == "dev" and model == "base" and m == 4 and sc != "natural":
                keep[(sc, m)] = False
            if phase == "dev_onset4" and sc == "natural":
                keep[(sc, m)] = False
        mt = mt.assign(run=run, model=model, phase=phase, ref_recall=rr, graded=keep)
        df = df.assign(run=run, model=model, phase=phase)
        chunks.append(df)
        months.append(mt.reset_index())
    return pd.concat(chunks, ignore_index=True), pd.concat(months, ignore_index=True)


def pooled_keys(df: pd.DataFrame, mt: pd.DataFrame):
    """Make scenario names unique across runs so the pooled grading keeps runs apart."""
    d = df.assign(scenario=df["run"] + ":" + df["scenario"])
    m = mt.assign(scenario=mt["run"] + ":" + mt["scenario"]).set_index(["scenario", "month"])
    return d, m, m["graded"]


def rules(d: pd.DataFrame, tol: float) -> dict[str, pd.Series]:
    roll = (
        d.sort_values("chunk_id")
        .groupby("scenario")["comb_recall_drop"]
        .transform(lambda s: s.rolling(EV["rolling_chunks"], min_periods=1).mean())
    )
    comb = d["comb_recall_drop"] > tol
    return {
        "textbook: any feature PSI > 0.2": d["baseline_psi_gt_0_2"],
        "textbook: any KS/chi-square p < 0.05": d["baseline_any_test"],
        "milestone-5 statistical: any family": d["alert_any"],
        "milestone-5 statistical: performance": d["alert_performance"],
        f"CBPE drop > {tol}": d["cbpe_recall_drop"] > tol,
        f"error-model drop > {tol}": d["em_recall_drop"] > tol,
        f"combined drop > {tol}": comb,
        f"combined drop > {tol}, rolling {EV['rolling_chunks']}": roll.loc[d.index] > tol,
        f"combined drop > {tol} OR hard data fault": comb | hard_dq(d),
        f"CBPE drop > {tol} OR hard data fault": (d["cbpe_recall_drop"] > tol) | hard_dq(d),
    }


def policy_eval(mt: pd.DataFrame, chunks: pd.DataFrame) -> pd.DataFrame:
    """Never / always / rule-based label-free threshold reset, graded on true labels."""
    rows = []
    k = EV["observe_chunks"]
    for model in ["base", "variant_v"]:
        bundle = load_bundle(model)
        em = fit_error_model(bundle)
        sub = chunks[chunks["model"] == model]
        ref_comb = float((sub["cbpe_recall"] + sub["cbpe_recall_drop"]).iloc[0] / 2) + float(
            (sub["em_recall"] + sub["em_recall_drop"]).iloc[0] / 2
        )
        for (run, phase), g in mt[(mt["model"] == model) & mt["graded"]].groupby(["run", "phase"]):
            for sc in g["scenario"].unique():
                stream = make_stream(model, sc, phase)
                labels = stream.labels.get(as_of_month=99)["label"]
                by_month: dict[int, list] = {}
                for ch in stream.chunks():
                    by_month.setdefault(ch.month, []).append(ch)
                for m, chs in by_month.items():
                    if not g[(g["scenario"] == sc) & (g["month"] == m)].shape[0]:
                        continue
                    obs, rest = chs[:k], chs[k:]
                    x_obs = pd.concat([c.data for c in obs])
                    s_obs = bundle.score(x_obs)
                    p_obs = (s_obs + em.predict(x_obs, s_obs)) / 2
                    est = expected_rates(p_obs, s_obs > bundle.threshold)["recall"]
                    new_thr = threshold_for_expected_fpr(s_obs, p_obs, FPR)
                    x_rest = pd.concat([c.data for c in rest])
                    s_rest = bundle.score(x_rest)
                    y_rest = labels.loc[x_rest.index].to_numpy()
                    keep = policy_outcome(y_rest, s_rest, bundle.threshold)
                    reset = policy_outcome(y_rest, s_rest, new_thr)
                    rows.append(
                        {
                            "run": run,
                            "scenario": sc,
                            "month": m,
                            "est_recall": est,
                            "est_drop": ref_comb - est,
                            "exp_frauds_rest": float(p_obs.mean()) * len(x_rest),
                            "true_frauds_rest": int(y_rest.sum()),
                            "keep_missed": keep["missed"],
                            "keep_fp": keep["false_pos"],
                            "reset_missed": reset["missed"],
                            "reset_fp": reset["false_pos"],
                            "rows_rest": len(x_rest),
                        }
                    )
    return pd.DataFrame(rows)


def policy_costs(p: pd.DataFrame, loss: float) -> tuple[pd.Series, pd.DataFrame]:
    rc, ac = EV["review_cost_per_flag"], EV["threshold_reset_cost"]
    act = np.array(
        [
            retrain_decision(r.est_recall, r.est_recall + r.est_drop, r.exp_frauds_rest, loss, ac)[
                0
            ]
            for r in p.itertuples()
        ]
    )
    keep_cost = p["keep_missed"] * loss + p["keep_fp"] * rc
    reset_cost = p["reset_missed"] * loss + p["reset_fp"] * rc + ac
    per = p[["run", "scenario", "month"]].assign(
        act=act, never=keep_cost, always=reset_cost, rule=np.where(act, reset_cost, keep_cost)
    )
    totals = per[["never", "always", "rule"]].sum()
    return totals, per


def main() -> int:
    chunks, mt = load_runs()
    d, m_idx, include = pooled_keys(chunks, mt)
    graded = mt[mt["graded"]]
    lines = ["# Development evaluation (milestone 6, months 4-5 only)", ""]
    lines += [
        f"Tolerance: a scenario-month is **degraded** when its true recall at the frozen "
        f"threshold is more than {TOL} below the reference half's realised recall "
        f"(base {graded.loc[graded.model == 'base', 'ref_recall'].iloc[0]:.3f}, Variant V "
        f"{graded.loc[graded.model == 'variant_v', 'ref_recall'].iloc[0]:.3f}). Truth is judged "
        "per scenario-month; a 10k chunk has about 115 frauds, too few for a stable recall.",
        "",
        "Runs: `base/dev` (change from month 5, on top of month 5's real drop), "
        "`base/dev_onset4` (change from month 4, where there is no real drop), "
        "`variant_v/dev` (natural only). Untouched duplicate months are graded once.",
        "",
        "## 1. Estimation error per scenario-month (recall at the frozen threshold)",
        "",
        graded[
            [
                "run",
                "scenario",
                "month",
                "source",
                "frauds",
                "truth",
                "cbpe",
                "em",
                "comb",
                "cbpe_err",
                "em_err",
                "comb_err",
                "const_err",
                "degraded",
            ]
        ].to_string(index=False, float_format=f4),
        "",
    ]
    err_rows = []
    for e in ["cbpe", "em", "comb", "const"]:
        v = graded[f"{e}_err"].to_numpy()
        lo, hi = bootstrap_mean_ci(np.abs(v))
        err_rows.append(
            {
                "estimator": e,
                "mean_abs_error": np.abs(v).mean(),
                "ci_low": lo,
                "ci_high": hi,
                "worst": v[np.argmax(np.abs(v))],
            }
        )
    real = graded[graded["source"] == "real"]
    lines += [
        "Mean absolute error over graded scenario-months (95% bootstrap CI over months; "
        "`const` = assume reference performance):",
        "",
        pd.DataFrame(err_rows).set_index("estimator").to_string(float_format=f4),
        "",
        "Real (not injected) months only, mean absolute error: "
        + ", ".join(
            f"{e} {real[f'{e}_err'].abs().mean():.4f}" for e in ["cbpe", "em", "comb", "const"]
        ),
        "",
    ]

    # 2. Alert rules
    res = {name: rule_metrics(d, a, m_idx, include) for name, a in rules(d, TOL).items()}
    lines += [
        "## 2. Alert rules (chunk level, graded against the month-level truth)",
        "",
        "`chunk_sensitivity` = share of chunks alerting in degraded months; "
        "`chunk_false_alarm` = share alerting in months that are not degraded; "
        "`median_delay_chunks` = chunks into a degraded month before the first alert (0 = first).",
        "",
        pd.DataFrame(res).T.to_string(float_format=f4),
        "",
    ]
    sweep = {}
    for tol in EV["tolerance_sweep"]:
        r = rules(d, tol)
        for est in ["CBPE", "combined"]:
            sweep[f"{est} drop > {tol} OR hard"] = rule_metrics(
                d, r[f"{est} drop > {tol} OR hard data fault"], m_idx, include
            )
    lines += [
        f"Alert tolerance sweep (truth tolerance fixed at {TOL}):",
        "",
        pd.DataFrame(sweep).T.to_string(float_format=f4),
        "",
    ]

    # Missed / false alarms of the chosen rule, by scenario-month
    chosen = rules(d, TOL)[f"CBPE drop > {TOL} OR hard data fault"]
    by = (
        d.assign(alert=chosen.to_numpy())
        .groupby(["scenario", "month"])["alert"]
        .mean()
        .rename("alert_share")
        .to_frame()
        .join(m_idx[["truth", "cbpe", "true_drop", "degraded", "graded"]])
    )
    by = by[by["graded"]].drop(columns="graded")
    lines += [
        "Chosen rule (CBPE drop OR hard data fault), share of chunks alerting per "
        "graded scenario-month:",
        "",
        by.to_string(float_format=f4),
        "",
    ]

    # 3. Disagreement between estimators
    null_thr = {}
    for model in ["base", "variant_v"]:
        nl = pd.read_parquet(OUT / f"null_{model}.parquet")
        alpha = CFG["monitor"]["false_alarm_rate_per_chunk"] / 9
        null_thr[model] = float(
            np.quantile((nl["cbpe_recall"] - nl["em_recall"]).abs(), 1 - alpha, method="higher")
        )
    d["disagree"] = d["est_disagreement"] > d["model"].map(null_thr)
    dis = d.groupby(["scenario", "month"])["disagree"].mean().rename("disagree_share")
    dis = dis.to_frame().join(m_idx[["graded"]])
    dis = dis[dis["graded"]].drop(columns="graded")
    lines += [
        "## 3. Do the two estimators disagree when something is wrong?",
        "",
        "Disagreement threshold = no-change quantile at the per-statistic alpha "
        f"(base {null_thr['base']:.4f}, Variant V {null_thr['variant_v']:.4f}).",
        "",
        dis.to_string(float_format=f4),
        "",
    ]

    # 4. Diagnosis: which feature do the data-quality statistics point to?
    diag = d.groupby(["scenario", "month"]).agg(
        top_missing=("dq_missing_feature", lambda s: s.mode().iloc[0]),
        top_out_of_range=("dq_out_of_range_feature", lambda s: s.mode().iloc[0]),
        top_psi=("max_psi_feature", lambda s: s.mode().iloc[0]),
        constant_cols=("dq_constant_cols", "max"),
        max_missing_inc=("dq_max_missing_increase", "mean"),
    )
    diag = diag.join(m_idx[["graded"]])
    diag = diag[diag["graded"]].drop(columns="graded")
    lines += [
        "## 4. Diagnosis: which feature the drift and data-quality statistics point to",
        "",
        diag.to_string(float_format=f4),
        "",
    ]

    # 5. Label-free action: reset the threshold to an estimated 5% FPR
    p = policy_eval(mt, chunks)
    lines += [
        "## 5. Label-free action: reset the threshold after the first "
        f"{EV['observe_chunks']} chunks of a month",
        "",
        "The new threshold gives an *estimated* 5% FPR on the observed chunks (combined "
        "estimator). It is applied to the rest of the month and graded on the true labels. "
        "Rule: act when the expected cost of fraud missed because of the estimated drop "
        "exceeds the action cost (`retrain_decision`). Costs are assumptions: review "
        f"{EV['review_cost_per_flag']} per false positive, action "
        f"{EV['threshold_reset_cost']}.",
        "",
        p.assign(
            keep_recall=1 - p["keep_missed"] / p["true_frauds_rest"],
            reset_recall=1 - p["reset_missed"] / p["true_frauds_rest"],
            keep_fpr=p["keep_fp"] / (p["rows_rest"] - p["true_frauds_rest"]),
            reset_fpr=p["reset_fp"] / (p["rows_rest"] - p["true_frauds_rest"]),
        )[
            [
                "run",
                "scenario",
                "month",
                "est_drop",
                "keep_recall",
                "reset_recall",
                "keep_fpr",
                "reset_fpr",
            ]
        ].to_string(index=False, float_format=f4),
        "",
    ]
    tot_rows = {}
    for loss in EV["loss_sweep"]:
        totals, per = policy_costs(p, loss)
        tot_rows[f"loss {loss}"] = {**totals.to_dict(), "times_acted": int(per["act"].sum())}
    lines += [
        f"Total cost over {len(p)} graded scenario-months, by assumed loss per missed fraud:",
        "",
        pd.DataFrame(tot_rows).T.to_string(float_format=lambda v: f"{v:,.0f}"),
        "",
    ]
    out = resolve("reports/06_dev_evaluation.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    p.to_csv(resolve("reports/06_policy_eval.tsv"), sep="\t", index=False)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
