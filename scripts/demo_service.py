"""Milestone 8 demo: replay months 4-7 (base model, natural data) through the real service.

Run: python -I scripts/demo_service.py
- each 10k-row chunk is POSTed to /score/base (FastAPI, in-process test client);
- at the end of each month the batch job monitors the new requests (no labels);
- that month's outcomes are loaded into the store, but SQL releases them 2 months later;
- writes reports/08_service_demo.md with the SQL monitoring views.
"""

from __future__ import annotations

import sys
import time

from fastapi.testclient import TestClient

from lfm.batch import run_batch
from lfm.config import load_config, resolve
from lfm.pipeline import build_monitor, load_bundle, make_stream
from lfm.service import create_app
from lfm.store import Store

CFG = load_config()
MODEL = "base"


def main() -> int:
    t0 = time.time()
    db = resolve("data/processed/service_demo.duckdb")
    db.unlink(missing_ok=True)
    store = Store(db, CFG["replay"]["label_delay_months"])
    client = TestClient(create_app({MODEL: load_bundle(MODEL)}, store))
    monitor = build_monitor(MODEL)
    al = CFG["alerting"]

    stream = make_stream(MODEL, "natural", "final")  # months 4-7, no injected change
    labels = stream.labels.get(as_of_month=99)  # outcomes, fed to the store month by month
    by_month: dict[int, list] = {}
    for ch in stream.chunks():
        by_month.setdefault(ch.month, []).append(ch)

    lines = ["# Service demo (milestone 8): months 4-7, base model, natural data", ""]
    for m in sorted(by_month):
        for ch in by_month[m]:
            body = {
                "month": m,
                "applications": ch.data.drop(columns="month").to_dict(orient="records"),
                "row_ids": ch.data.index.tolist(),
            }
            r = client.post(f"/score/{MODEL}", json=body)
            r.raise_for_status()
        mon = run_batch(store, MODEL, monitor, al["recall_drop_tolerance"], al["hard_dq"])
        lab = labels[labels["month"] == m].reset_index().assign(model=MODEL)
        store.add_labels(lab)
        released = store.released_labels(m)["month"].unique().tolist()
        print(
            f"month {m}: {len(by_month[m])} requests scored, {len(mon)} monitored, "
            f"{int(mon['alert'].sum())} alerts; labels released by now: {sorted(released)} "
            f"({time.time() - t0:.0f}s)"
        )
        lines.append(
            f"- End of month {m}: {len(mon)} requests monitored, {int(mon['alert'].sum())} "
            f"alerted; labels released for months {sorted(released) or 'none'}."
        )

    f4 = lambda v: f"{v:.4f}"  # noqa: E731
    lines += [
        "",
        "## `monthly_overview` (label-free)",
        "",
        store.query("monthly_overview").to_string(index=False, float_format=f4),
        "",
        "## `realised_performance` as of month 7 (labels for months 4-5 released)",
        "",
        store.query("realised_performance", as_of=7).to_string(index=False, float_format=f4),
        "",
        "## `realised_performance` as of month 9 (all labels released)",
        "",
        store.query("realised_performance", as_of=9).to_string(index=False, float_format=f4),
        "",
        "## `alert_log` (first 10)",
        "",
        store.query("alert_log").head(10).to_string(index=False, float_format=f4),
        "",
        "Same endpoints over HTTP: `GET /monitor/overview`, `GET /monitor/alerts`, "
        "`GET /monitor/realised/{as_of}`.",
        "",
    ]
    assert client.get("/monitor/realised/7").status_code == 200
    resolve("reports/08_service_demo.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"done in {time.time() - t0:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
