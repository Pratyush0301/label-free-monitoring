"""Milestone 4 check: does each scenario change what it should, and by how much?

Run: python -I scripts/scenario_sanity.py
Development months only (4-5, onset in month 5). Reads labels after the fact to
measure each scenario's true effect: this is the ground truth the monitor will be
graded against, not something the monitor sees.
"""

from __future__ import annotations

import sys

import pandas as pd
from sklearn.metrics import roc_auc_score

from lfm.config import load_config, resolve
from lfm.drift import psi
from lfm.metrics import rates_at_threshold, recall_at_fpr
from lfm.pipeline import is_injected, load_bundle, make_stream

CFG = load_config()
FPR = CFG["metric"]["fpr_budget"]


def main() -> int:
    rows = []
    for model_name, scenarios in CFG["scenarios"]["runs"].items():
        bundle = load_bundle(model_name)
        ref_scores = pd.read_parquet(
            resolve(CFG["model"]["processed_dir"]) / f"{model_name}_reference_scores.parquet"
        )["score"]
        for sc in scenarios:
            stream = make_stream(model_name, sc, "dev")
            feats = stream.features
            # Sanity check uses all dev labels at the end of the run (as of month 7)
            labels = stream.labels.get(as_of_month=99)["label"]
            score = pd.Series(bundle.score(feats), index=feats.index)
            for m, idx in feats.groupby("month").groups.items():
                y, s = labels.loc[idx].to_numpy(), score.loc[idx].to_numpy()
                r = rates_at_threshold(y, s, bundle.threshold)
                rows.append(
                    {
                        "model": model_name,
                        "scenario": sc,
                        "source": "injected" if is_injected(sc) else "real",
                        "month": m,
                        "rows": len(idx),
                        "chunks": feats.loc[idx, "chunk_id"].nunique(),
                        "fraud_rate": y.mean(),
                        "mean_score": s.mean(),
                        "score_psi": psi(ref_scores, pd.Series(s), categorical=False),
                        "flag_rate": r["flag_rate"],
                        "recall_frozen": r["recall"],
                        "fpr_frozen": r["fpr"],
                        "recall_at_5fpr": recall_at_fpr(y, s, FPR),
                        "auc": roc_auc_score(y, s),
                    }
                )
            print(model_name, sc, "done")
    res = pd.DataFrame(rows)
    out = resolve("reports/04_scenario_sanity.md")
    lines = [
        "# Scenario sanity check (milestone 4, development months only)",
        "",
        "Month 4 is untouched in every scenario; injected changes start in month 5. "
        "Metrics use labels after the fact: they are the truth the monitor is graded on. "
        "`score_psi` is the PSI of the model's scores against the reference half of month 3. "
        "Frozen threshold = 5% FPR on the calibration half of month 3.",
        "",
        res.to_string(index=False, float_format=lambda v: f"{v:.4f}"),
        "",
    ]
    out.write_text("\n".join(lines), encoding="utf-8")
    res.to_csv(resolve("reports/04_scenario_sanity.tsv"), sep="\t", index=False)
    print(res.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
