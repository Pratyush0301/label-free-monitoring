"""Label-free monitor. Everything here works from features and scores only.

Per chunk it computes:
- performance estimates: confidence-based (CBPE-style, from the calibrated score) and an
  error model (DLE-style: a second model, trained on labelled reference data, that predicts
  the chance each row is fraud from its features and the primary score);
- score drift: PSI of scores, change in the share flagged;
- feature drift: per-feature PSI, and a domain classifier (reference rows vs chunk rows);
- data quality: missing-share increase, values outside the reference range, unseen
  categories, columns that became constant;
- textbook baselines: any feature PSI > 0.2; any per-feature KS / chi-square p < 0.05.

Alert thresholds come from a false-alarm budget on no-change chunks (`fit_thresholds`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict

from lfm.drift import is_categorical, psi_from_shares

ALERT_STATS = [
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
FAMILIES = {
    "performance": ["cbpe_recall_drop", "em_recall_drop"],
    "score_drift": ["flag_rate_change", "score_psi"],
    "feature_drift": ["domain_auc", "max_feature_psi"],
    "data_quality": ["dq_max_missing_increase", "dq_max_out_of_range", "dq_max_unseen"],
}


# ---------- performance estimation ----------


def expected_rates(q: np.ndarray, flag: np.ndarray) -> dict[str, float]:
    """Expected recall and FPR at a fixed decision, given P(fraud) per row."""
    q, flag = np.asarray(q, float), np.asarray(flag, bool)
    return {
        "recall": float((q * flag).sum() / q.sum()),
        "fpr": float(((1 - q) * flag).sum() / (1 - q).sum()),
    }


def expected_recall_at_fpr(q: np.ndarray, score: np.ndarray, fpr: float) -> float:
    """Expected recall when the threshold is re-set so that the *expected* FPR is `fpr`."""
    order = np.argsort(-np.asarray(score))
    qo = np.asarray(q, float)[order]
    cfp = np.cumsum(1 - qo) / (1 - qo).sum()
    ctp = np.cumsum(qo) / qo.sum()
    k = int(np.searchsorted(cfp, fpr, side="right"))
    return float(ctp[k - 1]) if k > 0 else 0.0


class ErrorModel:
    """DLE-style estimator: predicts P(fraud | features, primary score) on new rows."""

    def __init__(self, spec, seed: int):
        self.spec = spec
        self.clf = HistGradientBoostingClassifier(
            learning_rate=0.05,
            max_leaf_nodes=15,
            min_samples_leaf=200,
            max_iter=300,
            early_stopping=True,
            validation_fraction=0.2,
            n_iter_no_change=30,
            categorical_features="from_dtype",
            random_state=seed,
        )

    def _x(self, raw: pd.DataFrame, score: np.ndarray) -> pd.DataFrame:
        x = self.spec.transform(raw)
        x["_primary_score"] = score
        return x

    def fit(self, raw: pd.DataFrame, score: np.ndarray, y: np.ndarray) -> ErrorModel:
        self.clf.fit(self._x(raw, score), y)
        return self

    def predict(self, raw: pd.DataFrame, score: np.ndarray) -> np.ndarray:
        return self.clf.predict_proba(self._x(raw, score))[:, 1]


# ---------- drift ----------


class PsiProfile:
    """Reference bins and shares fixed once; PSI of new data is then cheap."""

    def __init__(self, ref: pd.Series, categorical: bool, bins: int = 10, neg_missing=False):
        self.categorical, self.neg_missing = categorical, neg_missing
        if categorical:
            self.levels = list(ref.dropna().unique())
        else:
            v = ref.to_numpy(float)
            ok = v[~self._missing(v)]
            self.edges = np.unique(np.quantile(ok, np.linspace(0, 1, bins + 1)[1:-1]))
        self.p = self.shares(ref)

    def _missing(self, v: np.ndarray) -> np.ndarray:
        m = np.isnan(v)
        return m | (v < 0) if self.neg_missing else m

    def shares(self, s: pd.Series) -> np.ndarray:
        if self.categorical:
            known = s.value_counts(normalize=True).reindex(self.levels, fill_value=0).to_numpy()
            return np.append(known, max(0.0, 1 - known.sum()))  # missing + unseen
        v = s.to_numpy(float)
        miss = self._missing(v)
        idx = np.searchsorted(self.edges, v[~miss], side="right")
        counts = np.bincount(idx, minlength=len(self.edges) + 1) / len(v)
        return np.append(counts, miss.mean())

    def psi(self, s: pd.Series) -> float:
        return psi_from_shares(self.p, self.shares(s))


def domain_auc(ref_x: pd.DataFrame, cur_x: pd.DataFrame, seed: int) -> float:
    """Cross-validated AUC of a classifier telling reference rows from chunk rows (0.5 = same)."""
    x = pd.concat([ref_x, cur_x], ignore_index=True)
    y = np.r_[np.zeros(len(ref_x)), np.ones(len(cur_x))]
    clf = HistGradientBoostingClassifier(
        max_iter=50,
        max_leaf_nodes=15,
        early_stopping=False,
        categorical_features="from_dtype",
        random_state=seed,
    )
    cv = StratifiedKFold(2, shuffle=True, random_state=seed)
    p = cross_val_predict(clf, x, y, cv=cv, method="predict_proba")[:, 1]
    return float(roc_auc_score(y, p))


# ---------- monitor ----------


class Monitor:
    def __init__(
        self,
        bundle,
        error_model: ErrorModel,
        ref_raw: pd.DataFrame,
        missing_if_negative: list[str],
        fpr_budget: float,
        bins: int = 10,
        max_levels: int = 20,
        domain_ref_size: int = 10_000,
        seed: int = 0,
    ):
        self.b, self.em, self.fpr_budget, self.seed = bundle, error_model, fpr_budget, seed
        self.features = bundle.spec.columns
        self.neg_missing = set(missing_if_negative)
        self.cat = {f: is_categorical(ref_raw[f], max_levels) for f in self.features}

        ref_score = bundle.score(ref_raw)
        ref_flag = ref_score > bundle.threshold
        self.ref_flag_rate = float(ref_flag.mean())
        self.ref_cbpe_recall = expected_rates(ref_score, ref_flag)["recall"]
        q = error_model.predict(ref_raw, ref_score)
        self.ref_em_recall = expected_rates(q, ref_flag)["recall"]
        self.score_profile = PsiProfile(pd.Series(ref_score), categorical=False)
        self.profiles = {
            f: PsiProfile(ref_raw[f], self.cat[f], bins, f in self.neg_missing)
            for f in self.features
        }
        self.ref_missing = {f: self.missing_share(ref_raw[f], f) for f in self.features}
        self.ranges = {}
        for f in self.features:
            if not self.cat[f]:
                v = ref_raw[f].to_numpy(float)
                v = v[~self._missing_mask(v, f)]
                self.ranges[f] = (v.min(), v.max())
        self.ref_nunique = {f: ref_raw[f].nunique() for f in self.features}
        rng = np.random.default_rng(seed)
        n = min(domain_ref_size, len(ref_raw))
        idx = rng.choice(len(ref_raw), n, replace=False)
        self.domain_ref = bundle.spec.transform(ref_raw.iloc[idx])
        self.ref_raw = ref_raw  # for the textbook per-feature tests

    def _missing_mask(self, v: np.ndarray, f: str) -> np.ndarray:
        m = np.isnan(v)
        return m | (v < 0) if f in self.neg_missing else m

    def missing_share(self, s: pd.Series, f: str) -> float:
        if pd.api.types.is_numeric_dtype(s):
            return float(self._missing_mask(s.to_numpy(float), f).mean())
        return float(s.isna().mean())

    def _textbook_tests(self, raw: pd.DataFrame) -> int:
        """Number of features with p < 0.05 (KS for numeric, chi-square for categorical)."""
        n_sig = 0
        for f in self.features:
            r, c = self.ref_raw[f], raw[f]
            if self.cat[f]:
                # Missing counts as its own level, so an all-missing chunk still has counts
                r, c = (
                    r.astype(object).fillna("__missing__"),
                    c.astype(object).fillna("__missing__"),
                )
                levels = sorted(set(r.unique()) | set(c.unique()), key=str)
                table = np.array(
                    [
                        r.value_counts().reindex(levels, fill_value=0),
                        c.value_counts().reindex(levels, fill_value=0),
                    ]
                )
                table = table[:, table.sum(axis=0) > 0]
                p = stats.chi2_contingency(table)[1] if table.shape[1] > 1 else 1.0
            else:
                p = stats.ks_2samp(r.to_numpy(float), c.to_numpy(float)).pvalue
            n_sig += p < 0.05
        return int(n_sig)

    def stats(self, raw: pd.DataFrame, with_domain: bool = True, with_tests: bool = True) -> dict:
        score = self.b.score(raw)
        flag = score > self.b.threshold
        q = self.em.predict(raw, score)
        cb, em = expected_rates(score, flag), expected_rates(q, flag)
        out = {
            "n": len(raw),
            "mean_score": float(score.mean()),
            "flag_rate": float(flag.mean()),
            "flag_rate_change": abs(float(flag.mean()) - self.ref_flag_rate),
            "score_psi": self.score_profile.psi(pd.Series(score)),
            "cbpe_recall": cb["recall"],
            "cbpe_fpr": cb["fpr"],
            "cbpe_recall_at_5fpr": expected_recall_at_fpr(score, score, self.fpr_budget),
            "cbpe_fraud_rate": float(score.mean()),
            "cbpe_recall_drop": self.ref_cbpe_recall - cb["recall"],
            "em_recall": em["recall"],
            "em_fpr": em["fpr"],
            "em_recall_at_5fpr": expected_recall_at_fpr(q, score, self.fpr_budget),
            "em_fraud_rate": float(q.mean()),
            "em_recall_drop": self.ref_em_recall - em["recall"],
        }
        psis = {f: self.profiles[f].psi(raw[f]) for f in self.features}
        top = max(psis, key=psis.get)
        out |= {
            "max_feature_psi": psis[top],
            "max_psi_feature": top,
            "n_features_psi_gt_0_2": sum(v > 0.2 for v in psis.values()),
        }
        out |= {f"psi__{f}": v for f, v in psis.items()}

        miss_inc = {f: self.missing_share(raw[f], f) - self.ref_missing[f] for f in self.features}
        oor = {}
        for f, (lo, hi) in self.ranges.items():
            v = raw[f].to_numpy(float)
            v = v[~self._missing_mask(v, f)]
            oor[f] = float(((v < lo) | (v > hi)).mean()) if len(v) else 0.0
        unseen = {}
        for f in self.features:
            if self.cat[f]:
                s = raw[f].dropna()
                unseen[f] = float((~s.isin(self.profiles[f].levels)).mean()) if len(s) else 0.0
        worst = max(miss_inc, key=miss_inc.get)
        out |= {
            "dq_max_missing_increase": miss_inc[worst],
            "dq_missing_feature": worst,
            "dq_max_out_of_range": max(oor.values()) if oor else 0.0,
            "dq_out_of_range_feature": max(oor, key=oor.get) if oor else "",
            "dq_max_unseen": max(unseen.values()) if unseen else 0.0,
            "dq_constant_cols": sum(
                raw[f].nunique(dropna=False) == 1 and self.ref_nunique[f] > 1 for f in self.features
            ),
        }
        out["domain_auc"] = (
            domain_auc(self.domain_ref, self.b.spec.transform(raw), self.seed)
            if with_domain
            else np.nan
        )
        if with_tests:
            out["n_features_test_p_lt_0_05"] = self._textbook_tests(raw)
        return out


# ---------- thresholds and alerts ----------


def fit_thresholds(null: pd.DataFrame, alpha_per_stat: float) -> dict[str, float]:
    """Upper (1 - alpha) quantile of each statistic on no-change chunks.

    domain_auc is computed on fewer null chunks (it is slow), so its threshold uses a
    normal approximation (mean + z * sd); the others use the empirical quantile.
    """
    thr = {}
    z = stats.norm.ppf(1 - alpha_per_stat)
    for s in ALERT_STATS:
        v = null[s].dropna().to_numpy()
        if s == "domain_auc":
            thr[s] = float(v.mean() + z * v.std(ddof=1))
        else:
            thr[s] = float(np.quantile(v, 1 - alpha_per_stat, method="higher"))
    return thr


def apply_alerts(df: pd.DataFrame, thr: dict[str, float]) -> pd.DataFrame:
    df = df.copy()
    for s, t in thr.items():
        df[f"alert_{s}"] = df[s] > t
    df["alert_dq_constant"] = df["dq_constant_cols"] > 0
    for fam, members in FAMILIES.items():
        cols = [f"alert_{m}" for m in members]
        if fam == "data_quality":
            cols.append("alert_dq_constant")
        df[f"alert_{fam}"] = df[cols].any(axis=1)
    df["alert_any"] = df[[f"alert_{f}" for f in FAMILIES]].any(axis=1)
    df["baseline_psi_gt_0_2"] = df["n_features_psi_gt_0_2"] > 0
    if "n_features_test_p_lt_0_05" in df:
        df["baseline_any_test"] = df["n_features_test_p_lt_0_05"] > 0
    return df


def retrain_decision(
    est_recall: float,
    ref_recall: float,
    expected_frauds: float,
    loss_per_missed_fraud: float,
    retrain_cost: float,
    recovery: float = 1.0,
) -> tuple[bool, float]:
    """Retrain if the expected cost of fraud missed because of the drop exceeds retrain cost.

    expected extra missed frauds = max(0, ref_recall - est_recall) * expected_frauds * recovery
    Returns (retrain?, expected net saving of retraining).
    """
    extra_missed = max(0.0, ref_recall - est_recall) * expected_frauds * recovery
    saving = extra_missed * loss_per_missed_fraud - retrain_cost
    return saving > 0, saving
