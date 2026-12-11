import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.linear_model import LogisticRegression

from lfm.batch import run_batch
from lfm.features import FeatureSpec
from lfm.pipeline import Bundle
from lfm.service import create_app
from lfm.store import Store


def toy_bundle():
    rng = np.random.default_rng(0)
    x = pd.DataFrame({"a": rng.normal(size=500), "b": rng.normal(size=500)})
    y = (x["a"] + rng.normal(size=500) > 1).astype(int)
    spec = FeatureSpec(["a", "b"])
    return Bundle("toy", spec, LogisticRegression().fit(x, y), threshold=0.5)


def apps(n, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"a": rng.normal(size=n), "b": rng.normal(size=n)})


@pytest.fixture
def client_store():
    store = Store(":memory:")
    return TestClient(create_app({"toy": toy_bundle()}, store)), store


def test_score_endpoint_logs_inputs_and_predictions(client_store):
    client, store = client_store
    r = client.post(
        "/score/toy", json={"month": 4, "applications": apps(5).to_dict(orient="records")}
    )
    assert r.status_code == 200
    body = r.json()
    assert len(body["scores"]) == 5 and body["threshold"] == 0.5
    n = store.con.execute("SELECT count(*) FROM predictions").fetchone()[0]
    assert n == 5
    assert store.request_inputs(body["request_id"]).shape[0] == 5


def test_score_rejects_missing_features_and_unknown_model(client_store):
    client, _ = client_store
    bad = client.post("/score/toy", json={"month": 4, "applications": [{"a": 1.0}]})
    assert bad.status_code == 422
    unknown = client.post("/score/nope", json={"month": 4, "applications": [{"a": 1, "b": 2}]})
    assert unknown.status_code == 404


def test_released_labels_apply_delay_in_sql():
    store = Store(":memory:", label_delay=2)
    store.add_labels(
        pd.DataFrame({"row_id": [1, 2, 3], "model": "toy", "month": [4, 5, 6], "label": [1, 0, 1]})
    )
    assert store.released_labels(5).empty
    assert store.released_labels(6)["month"].tolist() == [4]
    assert sorted(store.released_labels(8)["month"]) == [4, 5, 6]


def test_realised_performance_uses_only_released_labels(client_store):
    client, store = client_store
    x = apps(200)
    rid = client.post(
        "/score/toy",
        json={"month": 4, "applications": x.to_dict(orient="records"), "row_ids": list(range(200))},
    ).json()["request_id"]
    store.add_labels(
        pd.DataFrame({"row_id": range(200), "model": "toy", "month": 4, "label": [1, 0] * 100})
    )
    assert store.query("realised_performance", as_of=5).empty
    rp = store.query("realised_performance", as_of=6)
    assert rp["frauds"].iloc[0] == 100
    assert rid


class StubMonitor:
    def stats(self, raw, with_domain=False, with_tests=False):
        return {
            "n": len(raw),
            "cbpe_recall": 0.4,
            "cbpe_recall_drop": 0.1 if raw["a"].mean() > 0 else 0.0,
            "dq_constant_cols": 0,
            "dq_max_missing_increase": 0.0,
            "dq_max_unseen": 0.0,
            "max_psi_feature": "a",
            "dq_missing_feature": "b",
            "psi__a": 0.1,
        }


def test_batch_monitors_each_request_once_and_flags_alerts(client_store):
    client, store = client_store
    for shift in (2.0, -2.0):
        x = apps(50) + shift
        client.post("/score/toy", json={"month": 4, "applications": x.to_dict(orient="records")})
    hard = {"missing_jump": 0.5, "unseen_share": 0.05}
    out = run_batch(store, "toy", StubMonitor(), 0.05, hard)
    assert len(out) == 2 and out["alert"].sum() == 1
    assert "psi__a" not in out.columns
    assert run_batch(store, "toy", StubMonitor(), 0.05, hard).empty
    ov = store.query("monthly_overview")
    assert ov["chunks_monitored"].iloc[0] == 2
    assert len(store.query("alert_log")) == 1


def test_overview_works_before_any_batch_has_run(client_store):
    client, store = client_store
    client.post("/score/toy", json={"month": 4, "applications": apps(5).to_dict(orient="records")})
    r = client.get("/monitor/overview")
    assert r.status_code == 200
    assert r.json()[0]["applications"] == 5 and r.json()[0]["chunks_monitored"] is None
    assert client.get("/monitor/alerts").json() == []
