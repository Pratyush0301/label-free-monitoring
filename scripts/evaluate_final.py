"""Milestone 7: final evaluation on months 6-7 with every setting frozen.

Run:
  python -I scripts/evaluate_final.py --dry-run   # same code on development month 5
  python -I scripts/evaluate_final.py             # final (needs run_monitor.py final first)

Settings come from config.yaml (`alerting`, `evaluation`, `final`) and are not changed
after the final monitor run.
"""

from __future__ import annotations

import sys
from functools import cache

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
from lfm.pipeline import (
    Bundle,
    _raw,
    fit_error_model,
    load_bundle,
    make_stream,
    phase_months,
    reference_recall,
)
from lfm.retrain import fit_bundle_parts, retrain_months

CFG = load_config()
LABEL, MONTH = CFG["data"]["label"], CFG["data"]["month"]
AL, EV, FIN = CFG["alerting"], CFG["evaluation"], CFG["final"]
TOL = AL["recall_drop_tolerance"]
FPR = CFG["metric"]["fpr_budget"]
DELAY = CFG["replay"]["label_delay_months"]
COSTS = CFG["monitor"]["costs"]
OUT = resolve(CFG["monitor"]["output_dir"])
MODELS = ["base", "variant_v"]
f4 = lambda v: f"{v:.4f}"  # noqa: E731


def chosen_rule(d: pd.DataFrame) -> pd.Series:
    h = AL["hard_dq"]
    return (d["cbpe_recall_drop"] > TOL) | hard_dq(d, h["missing_jump"], h["unseen_share"])


def comparison_rules(d: pd.DataFrame) -> dict[str, pd.Series]:
    return {
        f"chosen: CBPE drop > {TOL} OR hard data fault": chosen_rule(d),
        "textbook: any feature PSI > 0.2": d["baseline_psi_gt_0_2"],
        "textbook: any KS/chi-square p < 0.05": d["baseline_any_test"],
        "milestone-5 statistical: any family": d["alert_any"],
        f"combined drop > {TOL}": d["comb_recall_drop"] > TOL,
        f"error-model drop > {TOL}": d["em_recall_drop"] > TOL,
    }


def load(phase: str, eval_months: list[int]):
    onset = phase_months(phase)[1]
    chunks, months = [], []
    for model in MODELS:
        df = add_combined(pd.read_parquet(OUT / f"{phase}_{model}.parquet")).assign(model=model)
        df["alert_chosen"] = chosen_rule(df)
        mt = month_table(df, reference_recall(model), TOL).reset_index().assign(model=model)
        # Grade eval months; before the onset only the natural run (others are copies)
        mt["graded"] = mt["month"].isin(eval_months) & (
            (mt["month"] >= onset) | (mt["scenario"] == "natural")
        )
        chunks.append(df)
        months.append(mt)
    c, m = pd.concat(chunks, ignore_index=True), pd.concat(months, ignore_index=True)
    c["key"] = c["model"] + ":" + c["scenario"]
    m["key"] = m["model"] + ":" + m["scenario"]
    m["heldout"] = m["scenario"].isin(FIN["heldout_scenarios"])
    return c, m


@cache
def retrained(model: str, m: int, onset: int) -> Bundle:
    train_m, cal_m = retrain_months(m, DELAY)
    assert cal_m < onset, "retraining data must not include injected months"
    params = __import__("joblib").load(resolve(CFG["model"]["model_dir"]) / f"{model}.joblib")[
        "params"
    ]
    df = _raw(CFG["model"]["monitored"][model])
    spec, mdl, thr = fit_bundle_parts(
        df,
        LABEL,
        MONTH,
        CFG["model"]["drop_features"],
        params,
        train_m,
        cal_m,
        FPR,
        CFG["seed"],
        CFG["model"]["max_iter"],
    )
    print(f"retrained {model} for month {m}: train {train_m}, calibrate {cal_m}")
    return Bundle(f"{model}_retrained_m{m}", spec, mdl, thr)


def actions(c: pd.DataFrame, mt: pd.DataFrame, phase: str) -> pd.DataFrame:
    onset = phase_months(phase)[1]
    k = EV["observe_chunks"]
    loss = EV["loss_per_missed_fraud"]
    rows = []
    for model in MODELS:
        orig = load_bundle(model)
        em = fit_error_model(orig)
        ref_rec = reference_recall(model)
        sub_c = c[c["model"] == model]
        ref_comb = float(
            (sub_c["cbpe_recall"] + sub_c["cbpe_recall_drop"]).iloc[0] / 2
            + (sub_c["em_recall"] + sub_c["em_recall_drop"]).iloc[0] / 2
        )
        g = mt[(mt["model"] == model) & mt["graded"]]
        for sc in g["scenario"].unique():
            stream = make_stream(model, sc, phase)
            all_labels = stream.labels.get(as_of_month=99)["label"]  # grading only
            by_month: dict[int, list] = {}
            for ch in stream.chunks():
                by_month.setdefault(ch.month, []).append(ch)
            for m in sorted(g.loc[g["scenario"] == sc, "month"]):
                chs = by_month[m]
                obs, rest = chs[:k], chs[k:]
                x_obs = pd.concat([ch.data for ch in obs])
                x_rest = pd.concat([ch.data for ch in rest])
                y_rest = all_labels.loc[x_rest.index].to_numpy()

                # Label-free threshold reset (milestone 6 rule)
                s_obs = orig.score(x_obs)
                p_obs = (s_obs + em.predict(x_obs, s_obs)) / 2
                est = expected_rates(p_obs, s_obs > orig.threshold)["recall"]
                exp_frauds = float(p_obs.mean()) * len(x_rest)
                act_reset = retrain_decision(
                    est, ref_comb, exp_frauds, loss, EV["threshold_reset_cost"]
                )[0]
                new_thr = threshold_for_expected_fpr(s_obs, p_obs, FPR)
                s_rest = orig.score(x_rest)

                # Retrain decision at the start of month m, from what is known then
                prev = sub_c[(sub_c["scenario"] == sc) & (sub_c["month"] == m - 1)]
                alert_share = float(prev["alert_chosen"].mean()) if len(prev) else 0.0
                est_drop_prev = float(prev["cbpe_recall_drop"].mean()) if len(prev) else 0.0
                rel = stream.labels.get(as_of_month=m)  # released labels only
                rel = rel[rel["month"] == m - DELAY]
                if len(rel):
                    x_rel = stream.features.loc[rel.index]
                    real_rec = rates_at_threshold(
                        rel["label"].to_numpy(), orig.score(x_rel), orig.threshold
                    )["recall"]
                else:
                    real_rec = np.nan
                real_drop = ref_rec - real_rec if not np.isnan(real_rec) else 0.0
                trigger = alert_share > FIN["retrain"]["alert_share_trigger"] or real_drop > TOL
                drop = max(est_drop_prev, real_drop, 0.0)
                frauds_next = (
                    float(prev["cbpe_fraud_rate"].mean() * prev["n"].sum())
                    if len(prev)
                    else exp_frauds
                )
                saving_ok = retrain_decision(
                    ref_rec - drop, ref_rec, frauds_next, loss, COSTS["retrain_cost"]
                )[0]
                act_retrain = bool(trigger and saving_ok)

                rb = retrained(model, m, onset)
                out = {
                    "orig_keep": policy_outcome(y_rest, s_rest, orig.threshold),
                    "orig_reset": policy_outcome(y_rest, s_rest, new_thr),
                    "retrain_keep": policy_outcome(y_rest, rb.score(x_rest), rb.threshold),
                }
                row = {
                    "model": model,
                    "scenario": sc,
                    "month": m,
                    "frauds_rest": int(y_rest.sum()),
                    "negatives_rest": int((y_rest == 0).sum()),
                    "act_reset": bool(act_reset),
                    "prev_alert_share": alert_share,
                    "released_month": m - DELAY,
                    "released_recall": real_rec,
                    "act_retrain": act_retrain,
                }
                for name, o in out.items():
                    row[f"{name}_missed"] = o["missed"]
                    row[f"{name}_fp"] = o["false_pos"]
                rows.append(row)
    return pd.DataFrame(rows)


def policy_costs(a: pd.DataFrame, loss: float) -> pd.Series:
    rc = EV["review_cost_per_flag"]
    rs, rt = EV["threshold_reset_cost"], COSTS["retrain_cost"]

    def cost(prefix):
        return a[f"{prefix}_missed"] * loss + a[f"{prefix}_fp"] * rc

    keep, reset, retr = cost("orig_keep"), cost("orig_reset") + rs, cost("retrain_keep") + rt
    return pd.Series(
        {
            "never act": keep.sum(),
            "threshold reset (rule)": np.where(a["act_reset"], reset, keep).sum(),
            "retrain every month": retr.sum(),
            "retrain (rule)": np.where(a["act_retrain"], retr, keep).sum(),
            "retrain (rule), else reset (rule)": np.where(
                a["act_retrain"], retr, np.where(a["act_reset"], reset, keep)
            ).sum(),
        }
    )


def main(argv: list[str]) -> int:
    dry = "--dry-run" in argv
    if dry:
        phase, eval_months, suffix = "dev", [5], "_dryrun"
    else:
        phase, eval_months, suffix = "final", FIN["eval_months"], ""
        if not resolve(FIN["lock_file"]).exists():
            print("Run `run_monitor.py final` first.")
            return 1
    c, mt = load(phase, eval_months)
    g = mt[mt["graded"]]
    title = "DRY RUN on development month 5" if dry else "Final evaluation, months 6-7"
    lines = [
        f"# {title} (milestone 7)",
        "",
        "All settings frozen in `config.yaml` before the final run. A scenario-month is "
        f"degraded when true recall at the frozen threshold is more than {TOL} below the "
        "reference half's realised recall (base "
        f"{reference_recall('base'):.3f}, Variant V {reference_recall('variant_v'):.3f}). "
        f"Held-out scenarios (never run in development): {FIN['heldout_scenarios']}.",
        "",
        "## 1. Estimation error (recall at the frozen threshold, original model)",
        "",
        g[
            [
                "model",
                "scenario",
                "month",
                "source",
                "heldout",
                "frauds",
                "truth",
                "cbpe",
                "em",
                "comb",
                "cbpe_err",
                "em_err",
                "const_err",
                "degraded",
            ]
        ].to_string(index=False, float_format=f4),
        "",
    ]
    err = []
    for e in ["cbpe", "em", "comb", "const"]:
        for subset, gg in [("all", g), ("real", g[g["source"] == "real"])]:
            v = gg[f"{e}_err"].abs().to_numpy()
            lo, hi = bootstrap_mean_ci(v) if len(v) > 1 else (np.nan, np.nan)
            err.append(
                {"estimator": e, "months": subset, "n": len(v), "mae": v.mean(), "lo": lo, "hi": hi}
            )
    lines += [
        "Mean absolute error (95% bootstrap CI over scenario-months):",
        "",
        pd.DataFrame(err).to_string(index=False, float_format=f4),
        "",
    ]

    # Alerts
    m_idx = mt.set_index(["key", "month"]).rename_axis(["scenario", "month"])
    include = m_idx["graded"]
    d = c.assign(scenario=c["key"])
    res = {n: rule_metrics(d, a, m_idx, include) for n, a in comparison_rules(d).items()}
    per = (
        d.groupby(["scenario", "month"])["alert_chosen"]
        .mean()
        .rename("alert_share")
        .to_frame()
        .join(m_idx[["truth", "cbpe", "true_drop", "degraded", "heldout", "graded"]])
    )
    per = per[per["graded"]].drop(columns="graded")
    lines += [
        "## 2. Alerts",
        "",
        pd.DataFrame(res).T.to_string(float_format=f4),
        "",
        "Chosen rule, share of chunks alerting per graded scenario-month:",
        "",
        per.to_string(float_format=f4),
        "",
    ]

    # Diagnosis
    diag = d.groupby(["scenario", "month"]).agg(
        top_psi=("max_psi_feature", lambda s: s.mode().iloc[0]),
        top_missing=("dq_missing_feature", lambda s: s.mode().iloc[0]),
        top_out_of_range=("dq_out_of_range_feature", lambda s: s.mode().iloc[0]),
        constant_cols=("dq_constant_cols", "max"),
    )
    diag = diag.join(include)
    lines += [
        "## 3. Diagnosis (most frequent top-ranked feature per scenario-month)",
        "",
        diag[diag["graded"]].drop(columns="graded").to_string(),
        "",
    ]

    # Actions
    a = actions(c, mt, phase)
    show = a[["model", "scenario", "month", "act_reset", "released_recall", "act_retrain"]].copy()
    for p in ["orig_keep", "orig_reset", "retrain_keep"]:
        show[f"{p}_recall"] = 1 - a[f"{p}_missed"] / a["frauds_rest"]
        show[f"{p}_fpr"] = a[f"{p}_fp"] / a["negatives_rest"]
    lines += [
        "## 4. Actions, graded on the rest of each month after the first "
        f"{EV['observe_chunks']} chunks",
        "",
        "`orig_keep` = original model and threshold; `orig_reset` = label-free threshold "
        "reset; `retrain_keep` = model retrained at the start of the month on released "
        "labels only (train on months <= m-3, calibrate on m-2). `released_recall` = "
        "original model's recall on month m-2, whose labels arrive at month m.",
        "",
        show.to_string(index=False, float_format=f4),
        "",
    ]
    tot = pd.DataFrame({f"loss {L}": policy_costs(a, L) for L in EV["loss_sweep"]}).T
    lines += [
        f"Total cost over {len(a)} graded scenario-months (review {EV['review_cost_per_flag']}"
        f" per false positive, reset {EV['threshold_reset_cost']}, retrain "
        f"{COSTS['retrain_cost']}):",
        "",
        tot.to_string(float_format=lambda v: f"{v:,.0f}"),
        "",
    ]
    out = resolve(f"reports/07_final_evaluation{suffix}.md")
    out.write_text("\n".join(lines), encoding="utf-8")
    a.to_csv(resolve(f"reports/07_actions{suffix}.tsv"), sep="\t", index=False)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
