# Monitoring a fraud model before its labels arrive

Whether a bank application was fraud is known only weeks or months later. Until then the
team cannot measure the model's accuracy. This project builds a **label-free monitor**
and, more importantly, **grades it** once the delayed labels arrive. It answers three questions:

1. Has performance probably dropped? (label-free performance estimates)
2. Is it worth acting? (a cost rule: threshold reset or retraining)
3. When can the monitor not be trusted? (measured, not assumed)

## Results (final run on months 6–7, settings frozen beforehand, run once)

| Alert rule | Degraded months caught | False alarms (share of chunks) |
|---|---|---|
| **Estimated recall drop > 0.05, or a hard data fault (chosen)** | **10 / 11** | **5%** |
| Textbook: any feature PSI > 0.2 | 11 / 11 | 100% |
| Textbook: any KS / chi-square p < 0.05 | 11 / 11 | 100% |

- **Drift tests alert on every chunk** (including healthy months), because natural month-to-month drift is large. Alerting on *estimated performance against a business tolerance* is what works.
- **Measured blind spots:**
  - When fraud becomes more common, the confidence-based estimate overstates recall. The one missed month is of this kind, and the same thing happened naturally in month 6.
  - **Concept drift:** in the dataset's built-in case (Variant V), true recall falls from 0.77 to 0.32. The monitor alerts, but estimates 0.61, so it says "something is wrong", not "how wrong".
- **Label-free threshold reset:** re-setting the threshold to an estimated 5% false-positive rate was the cheapest action unless a missed fraud costs about 4,000 or more.
  - Retraining on released labels cannot fix drift that started inside the 2-month label delay.
- **Estimation error:** mean absolute error of the estimated recall was 0.089, against 0.157 for "assume nothing changed".

Details: [docs/07_final_results.md](docs/07_final_results.md). Development choices: [docs/06_dev_evaluation.md](docs/06_dev_evaluation.md).

## Data

**Source:** Bank Account Fraud (BAF) suite, NeurIPS 2022, by Feedzai ([Kaggle](https://www.kaggle.com/datasets/sgpjesus/bank-account-fraud-dataset-neurips-2022)).
- **What it is:** synthetic data, 6 × 1M applications, months 0–7.
- **Licence:** CC BY-NC-ND 4.0.
  - The data, and any modified copy of it (including the drift-injected scenarios), is **not** in this repository.
  - Scenarios are rebuilt in memory from the original files by code.
  - Trained models are not committed either.
- **Use:** per the datasheet, the models are for research and must not be used for real fraud detection.

## How it works

| Step | What | Code |
|---|---|---|
| Model | HistGradientBoosting on months 0–2. Platt-calibrated on half of month 3; the other half is the monitor's reference | `scripts/train_model.py` |
| Replay | Months 4–7 arrive in 10k-row chunks. Labels are released 2 months late (enforced in code and in SQL) | `src/lfm/replay.py` |
| Scenarios | Natural change, built-in Variant V drift, and injected covariate shift, prevalence shift, concept drift and data faults. Two scenarios were held out for the final run | `src/lfm/scenarios.py` |
| Monitor | CBPE-style and error-model (DLE-style) performance estimates; score drift, feature drift (PSI, domain classifier) and data-quality checks | `src/lfm/monitor.py` |
| Decisions | Alert rule and action fixed on months 4–5, then run once on months 6–7 | `scripts/evaluate_dev.py`, `scripts/evaluate_final.py` |
| Service | FastAPI scoring endpoint that logs to DuckDB; a batch monitoring job; SQL views | `src/lfm/service.py`, `src/lfm/store.py`, `src/lfm/batch.py` |

## Reproduce

Requires Python 3.12, and the BAF CSVs in `data/raw/`.

```bash
py -3.12 -m venv .venv && .venv/Scripts/activate      # Windows; use bin/activate elsewhere
pip install -e ".[dev]"
python -I scripts/verify_data.py          # checksums, rows, fraud rates (milestone 1)
python -I scripts/explore_data.py         # data understanding (2)
python -I scripts/train_model.py          # monitored models (3)
python -I scripts/scenario_sanity.py      # scenario effects (4)
python -I scripts/run_monitor.py dev      # monitor on months 4-5 (5)
python -I scripts/run_monitor.py dev_onset4
python -I scripts/evaluate_dev.py         # choose rules (6)
python -I scripts/run_monitor.py final    # months 4-7, refuses to run twice (7)
python -I scripts/evaluate_final.py
python -I scripts/demo_service.py         # service + DuckDB end to end (8)
pytest -q && ruff check .
```

Serve the model (after training):

```bash
uvicorn lfm.service:app_from_env --factory --port 8000
# POST /score/base   {"month": 6, "applications": [{...30 features...}]}
# GET  /monitor/overview, /monitor/alerts, /monitor/realised/{as_of}
```

A `Dockerfile` is included (the image is about 1.15 GB). It mounts `models/` at run time and doesn't bake them into the image.

```bash
docker build -t lfm:0.1.0 .
docker run -p 8000:8000 -v "$PWD/models:/app/models" lfm:0.1.0
```

I built this image and scored five real applications through the running container. `/health`, `/score/base`, `/monitor/overview` and `/monitor/alerts` all responded.

## Limitations

- **The data is synthetic,** so conclusions are about methods, not about real banks. Rows within a month have no time order.
- **Few test months:** only two, and only three healthy months in the final run, so the false-alarm rate is imprecise.
- **Injected scenarios reflect my assumptions.** The concept-drift injections are deliberately strong.
- **Costs are stated assumptions, varied in a sensitivity check.** The retrain rule fired every month, so its trigger is too loose.

## Project documents

`docs/01_project_plan.md` → `docs/07_final_results.md`, one per milestone. Generated tables are in `reports/`.
