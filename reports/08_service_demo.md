# Service demo (milestone 8): months 4-7, base model, natural data

- End of month 4: 13 requests monitored, 0 alerted; labels released for months none.
- End of month 5: 12 requests monitored, 12 alerted; labels released for months none.
- End of month 6: 11 requests monitored, 5 alerted; labels released for months [4].
- End of month 7: 10 requests monitored, 10 alerted; labels released for months [4, 5].

## `monthly_overview` (label-free)

model  month  applications  mean_score  flag_rate  chunks_monitored  alert_share  mean_est_recall
 base      4        127691      0.0099     0.0592                13       0.0000           0.5746
 base      5        119323      0.0074     0.0390                12       1.0000           0.4812
 base      6        108168      0.0088     0.0484                11       0.4545           0.5280
 base      7         96843      0.0078     0.0418                10       1.0000           0.5134

## `realised_performance` as of month 7 (labels for months 4-5 released)

model  month  frauds  recall    fpr
 base      4    1452  0.5902 0.0531
 base      5    1411  0.4635 0.0339

## `realised_performance` as of month 9 (all labels released)

model  month  frauds  recall    fpr
 base      4    1452  0.5902 0.0531
 base      5    1411  0.4635 0.0339
 base      6    1450  0.4690 0.0427
 base      7    1428  0.5014 0.0349

## `alert_log` (first 10)

model  month   request_id  est_recall  est_drop  hard_dq max_psi_feature        dq_missing_feature
 base      5 0e1854bb87a2      0.4787    0.0969    False     velocity_4w prev_address_months_count
 base      5 1147f16b6a72      0.4836    0.0921    False     velocity_4w prev_address_months_count
 base      5 7ce4d81977af      0.4483    0.1273    False     velocity_4w prev_address_months_count
 base      5 97d12eaf62d8      0.4948    0.0808    False     velocity_4w prev_address_months_count
 base      5 a03f9f0623e4      0.4986    0.0770    False     velocity_4w prev_address_months_count
 base      5 aa02f806592e      0.4601    0.1155    False     velocity_4w prev_address_months_count
 base      5 c2a9c318a0db      0.4931    0.0826    False     velocity_4w prev_address_months_count
 base      5 c499d6e42ce1      0.5080    0.0676    False     velocity_4w prev_address_months_count
 base      5 dddec5a9c695      0.4849    0.0907    False     velocity_4w prev_address_months_count
 base      5 ea861303c65b      0.4996    0.0760    False     velocity_4w prev_address_months_count

Same endpoints over HTTP: `GET /monitor/overview`, `GET /monitor/alerts`, `GET /monitor/realised/{as_of}`.
