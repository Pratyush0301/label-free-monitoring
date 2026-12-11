# Milestone 4: replay, delayed labels and scenarios

Code: `src/lfm/replay.py`, `src/lfm/scenarios.py`, `src/lfm/pipeline.py`. Check: `scripts/scenario_sanity.py`.
Results: `reports/04_scenario_sanity.md` (development months 4–5 only; months 6–7 not read).

## How the replay works

- **Chunks:** each replay month is shuffled and cut into near-equal chunks of about 10k rows (12–15 per month). BAF rows inside a month have no time order, so chunks are random samples of the month. This limitation is already noted in the plan.
- **Labels:** labels are split off before the monitor sees anything. A `LabelStore` releases month *m*'s labels only from month *m* + 2. Asking earlier raises `LabelNotReleasedError`.
  - Tests check three things: chunks never carry a label column; releases follow the delay; and a full walk through the stream never obtains a label younger than 2 months.
- **Timeline assumption:** the model was built once month 3's labels had matured, and deployment starts in month 4.
- **Scenario timing:** scenarios start at an onset month and leave earlier months untouched. Development runs use onset month 5 (month 4 is a clean stretch); the final run uses months 4–7 with onset month 7.
- **Licence:** modified data exists only in memory. Nothing derived from the data is written except scores, metrics and figures.

## What each scenario does to the base model (month 5 vs untouched month 4)

| Scenario | Source | Recall, frozen threshold | Recall at 5% FPR | AUC | Score PSI vs reference |
|---|---|---|---|---|---|
| natural | real | 0.59 → 0.46 | 0.58 → 0.54 | 0.908 → 0.894 | 0.009 → 0.015 |
| covariate_age (≥50 ×4) | injected | → 0.51 | → 0.55 | → 0.891 | → 0.014 |
| covariate_os (Windows ×3) | injected | → 0.52 | → 0.54 | → 0.894 | → 0.023 |
| prevalence_up (×2) | injected | → 0.46 | → 0.54 | → 0.894 | → 0.012 |
| prevalence_down (×0.5) | injected | → 0.46 | → 0.54 | → 0.897 | → 0.017 |
| concept_windows | injected | → **0.17** | → **0.22** | → **0.734** | → 0.015 |
| dq_missing_housing | injected | → **0.25** | → 0.50 | → 0.878 | → **0.077** |
| dq_constant_credit | injected | → 0.36 | → 0.52 | → 0.889 | → 0.057 |
| dq_units_session (×60) | injected | → 0.54 | → 0.53 | → 0.892 | → 0.077 |

Variant V (built-in drift) shows no loss yet in months 4–5 (recall at 5% FPR 0.74 → 0.75). Its drift is in months 6–7, which are reserved for the final run.

## What this means for the monitor

1. **Natural month 5 is a real, operational degradation.**
   - At the frozen threshold, recall drops from 0.59 to 0.46.
   - The cause is mostly lower scores: the frozen threshold now flags only 3.9% of applications (FPR 3.4%) instead of about 5%. Ranking quality fell much less (recall at 5% FPR 0.58 → 0.54).
   - A monitor should catch this, and it is visible without labels, because the flag rate moves.
2. **Prevalence shift does not change recall or FPR, by construction.** It changes the number of frauds and precision.
   - A confidence-based estimator will predict a change in recall here because calibration breaks. This is the expected false alarm the plan asked to show.
3. **Concept drift is invisible to score drift.** In concept_windows, recall collapses (0.22 at 5% FPR) while score PSI equals the natural case (0.015). Label-free methods should miss it, by design of the scenario.
4. **Data-quality faults hurt and are visible.** They give the largest score PSI (0.06–0.08) and big drops in recall at the frozen threshold, though less in ranking.
   - dq_units_session moves the scores a lot but barely changes recall. That is a case where an alert on drift alone would be a false alarm.
5. **The two covariate shifts are mild,** with small effects on recall. They are good tests of whether the monitor stays quiet when performance holds.

## Limitations

- **Resampling halves the month.** Covariate and prevalence-up scenarios sample without replacement, so month 5 has about 60k rows (6 chunks) instead of 120k. Estimates there are noisier.
- **One strength per scenario.** A severity sweep can be added in milestone 6 if detection results need it.
- **The concept scenario is extreme by design:** labels are shuffled in a segment with high fraud. Real concept drift is usually gradual.
