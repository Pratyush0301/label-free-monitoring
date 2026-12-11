# Milestone 2: what the data shows and what it changes

Numbers come from `reports/02_data_understanding.md` (BAF base set, month 3 as reference).

## Findings

1. **Strong natural drift in velocity and count features.**
   - `velocity_4w` has a month-vs-month-3 PSI of 1–4.6, which means nearly separate value ranges.
   - `velocity_24h`, `velocity_6h`, `zip_count_4w` and `date_of_birth_distinct_emails_4w` also drift, and grow steadily from month 4 to month 7.
   - These features behave like clocks: they mostly encode *when* an application arrived.
2. **Textbook thresholds would alert every month.**
   - At least one feature exceeds PSI 0.2 in every month.
   - With no real change, a 10k-row chunk of month 3 reaches PSI ≤ 0.002 at the 95th percentile.
   - So per-feature tests are too sensitive to be alerts on their own. This supports the plan's choices: false-alarm-budget thresholds and alerting on estimated performance rather than raw drift.
3. **Prevalence shift is real, not only injected.**
   - Base fraud rate rises from 0.92% (month 3) to 1.47% (month 7).
   - Volume falls from 151k to 97k rows per month.
4. **The feature–label link is fairly stable in the base set.**
   - Single-feature AUCs of the top features move by about ±0.05 across months.
   - The largest drop is `date_of_birth_distinct_emails_4w`: 0.64 in months 3–4, 0.59 in months 5–7.
   - No strong natural concept drift in the base set.
5. **Missing-value codes are common and unstable.**
   - `prev_address_months_count` is missing in 65–83% of rows per month, `intended_balcon_amount` in 70–82%, `bank_months_count` in 13–32%.
   - Missing shares move by up to 18 points between months, so they need their own PSI bin, which is already done.
6. **`device_fraud_count` is constant (always 0).** Drop it.
7. **Variants differ from base mainly in `customer_age`.**
   - Variants II–V have a max monthly PSI of about 0.72 on `customer_age`; Variant I about 0.06. Smaller follow-on shifts are in features correlated with age.
   - This fits the datasheet's description of group-size and prevalence bias on age.
8. **Variant V contains built-in concept drift in the test months.**
   - Its extra columns `x1` and `x2` predict fraud in months 0–5 (single-feature AUC 0.72–0.74).
   - They fall to chance in months 6–7 (AUC 0.50–0.51).
   - In Variant III the same columns stay predictive in all months.
   - This is a ready-made concept-drift case made by the dataset authors, not by me. It is the case label-free estimators should miss, which makes it the most valuable scenario.

## Decisions for milestone 3 (monitored model)

- **Drop `device_fraud_count`** because it is constant.
- **Keep the velocity features in the main model**, because real deployed models do use them, and record the drift they bring.
  - **Alternative:** train a second model without `velocity_4w`. Rejected for the main line because it hides the problem the monitor must face. It may be shown as a sensitivity check.
- **Add a second monitored model on Variant V with `x1` and `x2`.** Months 0–5 there look like base, so this model will lose its `x1`/`x2` signal in months 6–7, a label-free test of concept drift.
  - Months 6–7 stay untouched until the final evaluation (milestone 7), as planned.
- **Report feature drift as a ranked diagnostic, not as an alert.** Alerts come from estimated performance and from the false-alarm-budget thresholds.

## Limitations

- Categorical single-feature AUCs use in-sample fraud rates, so they are slightly optimistic.
- The meaning of `x1` and `x2` is inferred from their behaviour. Confirm it against the datasheet before the write-up.
