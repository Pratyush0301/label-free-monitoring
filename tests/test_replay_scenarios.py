import numpy as np
import pandas as pd
import pytest

from lfm.replay import LabelNotReleasedError, assign_chunks, build_stream
from lfm.scenarios import apply_scenario


def make_df(n_per_month=2000, months=(4, 5, 6, 7), rate=0.05, seed=0):
    rng = np.random.default_rng(seed)
    n = n_per_month * len(months)
    df = pd.DataFrame(
        {
            "month": np.repeat(months, n_per_month),
            "age": rng.choice([20, 30, 40, 50, 60], n),
            "os": rng.choice(["windows", "linux"], n),
            "score_feat": rng.normal(size=n),
            "sess": rng.uniform(0, 30, n),
        }
    )
    df["fraud_bool"] = (rng.random(n) < rate).astype(int)
    df.index.name = "row_id"
    return df


def test_stream_features_never_contain_label():
    s = build_stream(make_df(), "fraud_bool", 500, 2, np.random.default_rng(0), "none")
    assert "fraud_bool" not in s.features.columns
    for chunk in s.chunks():
        assert "fraud_bool" not in chunk.data.columns
        assert "label" not in chunk.data.columns


def test_labels_released_only_after_delay():
    s = build_stream(make_df(), "fraud_bool", 500, 2, np.random.default_rng(0), "none")
    assert s.labels.released_months(5) == []
    assert s.labels.released_months(6) == [4]
    assert s.labels.released_months(7) == [4, 5]
    with pytest.raises(LabelNotReleasedError):
        s.labels.get(as_of_month=6, months=[5])


def test_replay_loop_never_sees_unreleased_labels():
    """Walk the stream like the monitor does; every label read must be >= delay months old."""
    s = build_stream(make_df(), "fraud_bool", 500, 2, np.random.default_rng(0), "none")
    for chunk in s.chunks():
        got = s.labels.get(as_of_month=chunk.month)
        assert (got["month"] + 2 <= chunk.month).all()


def test_chunks_cover_each_month_once_and_stay_within_month():
    df = make_df()
    ids = assign_chunks(df, 500, np.random.default_rng(0))
    assert (ids >= 0).all()
    assert df.groupby(ids)["month"].nunique().max() == 1
    sizes = ids.value_counts()
    assert sizes.min() >= 450 and sizes.max() <= 550


def test_scenarios_leave_months_before_onset_untouched():
    df = make_df()
    spec = {"kind": "constant", "column": "sess", "value": 0}
    out = apply_scenario(df, "dq", spec, "fraud_bool", onset_month=6, seed=1)
    pd.testing.assert_frame_equal(out[out.month < 6], df[df.month < 6])
    assert (out.loc[out.month >= 6, "sess"] == 0).all()


def test_prevalence_scenario_hits_target_rate():
    df = make_df(n_per_month=20000)
    out = apply_scenario(
        df, "p", {"kind": "prevalence", "factor": 2.0}, "fraud_bool", onset_month=4, seed=1
    )
    before = df.groupby("month").fraud_bool.mean()
    after = out.groupby("month").fraud_bool.mean()
    assert np.allclose(after, 2 * before, rtol=0.02)


def test_covariate_scenario_overrepresents_segment_and_keeps_rows_unique():
    df = make_df(n_per_month=20000)
    spec = {
        "kind": "covariate",
        "segment": {"column": "age", "op": ">=", "value": 50},
        "weight": 4,
    }
    out = apply_scenario(df, "c", spec, "fraud_bool", onset_month=4, seed=1)
    assert (out.age >= 50).mean() > (df.age >= 50).mean() + 0.2
    assert out.index.is_unique


def test_concept_scenario_keeps_features_and_segment_rate():
    df = make_df(n_per_month=20000)
    spec = {"kind": "concept", "segment": {"column": "os", "value": "windows"}}
    out = apply_scenario(df, "k", spec, "fraud_bool", onset_month=4, seed=1)
    pd.testing.assert_frame_equal(out.drop(columns="fraud_bool"), df.drop(columns="fraud_bool"))
    seg = df.os == "windows"
    assert out.loc[seg, "fraud_bool"].sum() == df.loc[seg, "fraud_bool"].sum()
    assert not out.fraud_bool.equals(df.fraud_bool)


def test_scale_leaves_missing_codes():
    df = make_df()
    df.loc[df.index[:5], "sess"] = -1
    out = apply_scenario(
        df, "s", {"kind": "scale", "column": "sess", "factor": 60}, "fraud_bool", 4, 1
    )
    assert (out.loc[df.index[:5], "sess"] == -1).all()


def test_scenarios_are_reproducible():
    df = make_df()
    spec = {"kind": "prevalence", "factor": 0.5}
    a = apply_scenario(df, "p", spec, "fraud_bool", 4, seed=3)
    b = apply_scenario(df, "p", spec, "fraud_bool", 4, seed=3)
    pd.testing.assert_frame_equal(a, b)
