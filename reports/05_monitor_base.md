# Monitor: base (milestone 5, dev phase)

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
natural                   0.5922       0.5746     0.5550     1.0000             0.0769
covariate_age             0.5906       0.5745     0.5551     1.0000             0.0000
covariate_os              0.5890       0.5744     0.5548     1.0000             0.0769
prevalence_up             0.5904       0.5746     0.5551     1.0000             0.0769
prevalence_down           0.5892       0.5745     0.5549     1.0000             0.0000
concept_windows           0.5914       0.5742     0.5549     1.0000             0.0769
dq_missing_housing        0.5918       0.5745     0.5549     1.0000             0.1538
dq_constant_credit        0.5901       0.5745     0.5550     1.0000             0.0769
dq_units_session          0.5919       0.5739     0.5544     1.0000             0.2308

## Month 5: after onset (means over chunks)

`*_recall` = recall at the frozen threshold, `*_r5` = recall at 5% FPR; `alert_*` = share of chunks alerting; `baseline_*` = textbook rules (any feature PSI > 0.2; any per-feature KS/chi-square p < 0.05).

                      source  chunks  truth_recall  cbpe_recall  em_recall  truth_r5  cbpe_r5  em_r5  alert_performance  alert_score_drift  alert_feature_drift  alert_data_quality  alert_any  baseline_psi  baseline_tests
scenario                                                                                                                                                                                                                    
natural                 real      12        0.4630       0.4813     0.4566    0.5441   0.5368 0.5334             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_age       injected       6        0.5080       0.5209     0.4888    0.5476   0.5459 0.5211             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
covariate_os        injected       6        0.5145       0.5384     0.5066    0.5378   0.5497 0.5213             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_up       injected       6        0.4641       0.5273     0.5022    0.5407   0.5646 0.5525             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
prevalence_down     injected      12        0.4631       0.4533     0.4329    0.5429   0.5194 0.5229             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
concept_windows     injected      12        0.1727       0.4813     0.4568    0.2134   0.5369 0.5334             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_missing_housing  injected      12        0.2545       0.2220     0.2546    0.4992   0.3929 0.4600             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_constant_credit  injected      12        0.3621       0.3891     0.3932    0.5206   0.5146 0.5879             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000
dq_units_session    injected      12        0.5390       0.5389     0.4469    0.5312   0.5303 0.4387             1.0000             1.0000               1.0000              1.0000     1.0000        1.0000          1.0000

Full per-chunk results: `data/processed/monitor/dev_base.parquet` (not committed).
