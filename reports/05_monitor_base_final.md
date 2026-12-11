# Monitor: base (milestone 5, final phase)

## Estimators on the reference half of month 3 (labels known)

- realised recall (frozen threshold): 0.5533
- CBPE estimate: 0.5756
- error-model estimate: 0.5745
- error-model AUC: 0.9077
- error-model ECE: 0.0008
- primary-model ECE: 0.0008

## Alert thresholds from no-change chunks

1000 random 10,000-row chunks from the reference half, judged against the calibration half (domain classifier on 200). Even-numbered chunks fit the thresholds, odd-numbered ones check them. Budget 2% per chunk across 9 statistics, so alpha = 0.0022 each.

                         null_median  threshold  false_alarm_rate_fresh_null
cbpe_recall_drop              0.0070     0.0425                       0.0060
em_recall_drop                0.0008     0.0385                       0.0020
flag_rate_change              0.0013     0.0065                       0.0040
score_psi                     0.0009     0.0025                       0.0000
domain_auc                    0.5027     0.5165                       0.0000
max_feature_psi               0.0020     0.0034                       0.0060
dq_max_missing_increase       0.0019     0.0114                       0.0000
dq_max_out_of_range           0.0002     0.0005                       0.0020
dq_max_unseen                 0.0000     0.0000                       0.0000

Share of fresh no-change chunks raising each alert family:

alert_performance     0.0080
alert_score_drift     0.0040
alert_feature_drift   0.0060
alert_data_quality    0.0020
alert_any             0.0180

Textbook baseline (any feature PSI > 0.2) on the same chunks: 0.0000

## Month 4: no injected change yet (means over chunks)

                      truth_recall  cbpe_recall  em_recall  alert_any  alert_performance
scenario                                                                                
natural                     0.5913       0.5746     0.5551     1.0000             0.1538
covariate_age               0.5912       0.5747     0.5551     1.0000             0.0769
covariate_os                0.5919       0.5745     0.5550     1.0000             0.1538
prevalence_up               0.5902       0.5743     0.5548     1.0000             0.1538
prevalence_down             0.5890       0.5745     0.5550     1.0000             0.1538
concept_windows             0.5894       0.5743     0.5551     1.0000             0.0769
dq_missing_housing          0.5896       0.5743     0.5550     1.0000             0.0769
dq_constant_credit          0.5896       0.5743     0.5548     1.0000             0.0769
dq_units_session            0.5894       0.5746     0.5552     1.0000             0.0769
covariate_income_low        0.5901       0.5745     0.5549     1.0000             0.0769
concept_age_half            0.5880       0.5743     0.5549     1.0000             0.1538

## Month 7: after onset (means over chunks)

`*_recall` = recall at the frozen threshold, `*_r5` = recall at 5% FPR; `alert_*` = share of chunks alerting; `baseline_*` = textbook rules (any feature PSI > 0.2; any per-feature KS/chi-square p < 0.05).

                        source  chunks  truth_recall  cbpe_recall  em_recall  truth_r5  cbpe_r5  em_r5  alert_performance  alert_score_drift  alert_feature_drift  alert_data_quality  alert_any  baseline_psi  baseline_tests
scenario                                                                                                                                                                                                                      
natural                   real      10        0.5016       0.5134     0.5166    0.5748   0.5588 0.5797             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_age         injected       5        0.5254       0.5468     0.5477    0.5683   0.5652 0.5706             0.2000             0.8000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_os          injected       5        0.5411       0.5674     0.5632    0.5567   0.5677 0.5623             0.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_up         injected       5        0.5021       0.5654     0.5634    0.5684   0.5854 0.5865             0.0000             0.8000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_down       injected      10        0.4963       0.4780     0.4848    0.5642   0.5372 0.5672             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
concept_windows       injected      10        0.1936       0.5130     0.5164    0.2250   0.5584 0.5796             0.9000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_missing_housing    injected      10        0.2505       0.2416     0.3063    0.5097   0.4171 0.5253             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_constant_credit    injected      10        0.4049       0.4372     0.4551    0.5437   0.5298 0.6087             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_units_session      injected      10        0.5744       0.5763     0.5049    0.5638   0.5581 0.4840             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_income_low  injected       5        0.5003       0.4846     0.4917    0.5964   0.5505 0.5837             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
concept_age_half      injected      10        0.4251       0.5129     0.5165    0.4897   0.5585 0.5792             0.8000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000

Full per-chunk results: `data/processed/monitor/final_base.parquet` (not committed).
