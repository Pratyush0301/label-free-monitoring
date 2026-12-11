"""Glue: load a monitored model, build a scenario stream, score chunks."""

from __future__ import annotations

import zlib
from dataclasses import dataclass
from functools import cache

import joblib
import numpy as np
import pandas as pd

from lfm.config import load_config, resolve
from lfm.data import find_files, load
from lfm.replay import Stream, build_stream
from lfm.scenarios import INJECTED_KINDS, apply_scenario

CFG = load_config()


@dataclass
class Bundle:
    name: str
    spec: object
    model: object
    threshold: float

    def score(self, df: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(self.spec.transform(df))[:, 1]


def load_bundle(name: str) -> Bundle:
    b = joblib.load(resolve(CFG["model"]["model_dir"]) / f"{name}.joblib")
    return Bundle(name, b["spec"], b["model"], b["threshold"])


@cache
def _raw(file_key: str) -> pd.DataFrame:
    files = find_files(resolve(CFG["paths"]["raw_dir"]), CFG["data"]["file_patterns"])
    df = load(files[file_key])
    df.index.name = "row_id"
    return df


def phase_months(phase: str) -> tuple[list[int], int]:
    """(months, onset) for 'dev' or 'final'. The final phase must be asked for explicitly."""
    s = CFG["split"]
    sc = CFG["scenarios"]
    if phase == "dev":
        return s["dev_months"], sc["dev_onset_month"]
    if phase == "dev_onset4":
        # Same months, change from month 4: month 4 has no natural degradation, so this
        # isolates each scenario's effect from month 5's real drop.
        return s["dev_months"], s["dev_months"][0]
    if phase == "final":
        return s["dev_months"] + s["final_months"], sc["final_onset_month"]
    raise ValueError(phase)


def make_stream(model_name: str, scenario: str, phase: str = "dev") -> Stream:
    months, onset = phase_months(phase)
    df = _raw(CFG["model"]["monitored"][model_name])
    df = df[df[CFG["data"]["month"]].isin(months)]
    spec = CFG["scenarios"]["catalogue"][scenario]
    df = apply_scenario(df, scenario, spec, CFG["data"]["label"], onset, CFG["seed"])
    rng = np.random.default_rng([CFG["seed"], zlib.crc32(scenario.encode()), onset])
    return build_stream(
        df,
        CFG["data"]["label"],
        CFG["replay"]["chunk_size"],
        CFG["replay"]["label_delay_months"],
        rng,
        scenario,
    )


def is_injected(scenario: str) -> bool:
    return CFG["scenarios"]["catalogue"][scenario]["kind"] in INJECTED_KINDS


def month3_rows(model_name: str, kind: str) -> pd.DataFrame:
    """The 'reference' or 'calibration' half of month 3 used when the model was trained."""
    raw = _raw(CFG["model"]["monitored"][model_name])
    proc = resolve(CFG["model"]["processed_dir"])
    fname = "reference_scores" if kind == "reference" else "calibration_rows"
    ids = pd.read_parquet(proc / f"{model_name}_{fname}.parquet")["row_id"]
    rows = raw.loc[ids]
    assert (rows[CFG["data"]["month"]] == CFG["split"]["reference_month"]).all(), "bad row ids"
    return rows


def fit_error_model(bundle: Bundle):
    """Error model trained on the calibration half (labels known there)."""
    from lfm.monitor import ErrorModel

    cal = month3_rows(bundle.name, "calibration")
    y = cal[CFG["data"]["label"]].to_numpy()
    return ErrorModel(bundle.spec, CFG["seed"]).fit(cal, bundle.score(cal), y)


def reference_recall(model_name: str) -> float:
    """Realised recall at the frozen threshold on the reference half of month 3."""
    from lfm.metrics import rates_at_threshold

    proc = resolve(CFG["model"]["processed_dir"])
    r = pd.read_parquet(proc / f"{model_name}_reference_scores.parquet")
    thr = load_bundle(model_name).threshold
    return rates_at_threshold(r[CFG["data"]["label"]], r["score"], thr)["recall"]


def build_monitor(model_name: str):
    """Monitor for a trained model: reference = reference half of month 3."""
    from lfm.monitor import Monitor

    bundle = load_bundle(model_name)
    ref = month3_rows(model_name, "reference").drop(columns=[CFG["data"]["label"]])
    return Monitor(
        bundle,
        fit_error_model(bundle),
        ref,
        CFG["features"]["missing_if_negative"],
        CFG["metric"]["fpr_budget"],
        CFG["features"]["psi_bins"],
        CFG["features"]["max_categorical_levels"],
        CFG["monitor"]["domain_ref_size"],
        CFG["seed"],
    )
