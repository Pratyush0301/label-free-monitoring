# DRY RUN on development month 5 (milestone 7)

All settings frozen in `config.yaml` before the final run. A scenario-month is degraded when true recall at the frozen threshold is more than 0.05 below the reference half's realised recall (base 0.553, Variant V 0.772). Held-out scenarios (never run in development): ['covariate_income_low', 'concept_age_half'].

## 1. Estimation error (recall at the frozen threshold, original model)

    model           scenario  month   source  heldout  frauds  truth   cbpe     em   comb  cbpe_err  em_err  const_err  degraded
     base            natural      5     real    False    1411 0.4630 0.4813 0.4566 0.4689    0.0183 -0.0064     0.0903      True
     base      covariate_age      5 injected    False     806 0.5080 0.5209 0.4888 0.5049    0.0129 -0.0192     0.0453     False
     base       covariate_os      5 injected    False     865 0.5145 0.5384 0.5066 0.5225    0.0238 -0.0080     0.0388     False
     base      prevalence_up      5 injected    False    1411 0.4641 0.5273 0.5022 0.5148    0.0632  0.0381     0.0892      True
     base    prevalence_down      5 injected    False     701 0.4631 0.4533 0.4329 0.4431   -0.0099 -0.0302     0.0901      True
     base    concept_windows      5 injected    False    1411 0.1727 0.4813 0.4568 0.4691    0.3086  0.2840     0.3805      True
     base dq_missing_housing      5 injected    False    1411 0.2545 0.2220 0.2546 0.2383   -0.0325  0.0002     0.2988      True
     base dq_constant_credit      5 injected    False    1411 0.3621 0.3891 0.3932 0.3912    0.0270  0.0311     0.1912      True
     base   dq_units_session      5 injected    False    1411 0.5390 0.5389 0.4469 0.4929   -0.0001 -0.0921     0.0143     False
variant_v            natural      5     real    False    1342 0.6907 0.7051 0.6820 0.6936    0.0144 -0.0087     0.0810      True

Mean absolute error (95% bootstrap CI over scenario-months):

estimator months  n    mae     lo     hi
     cbpe    all 10 0.0511 0.0149 0.1159
     cbpe   real  2 0.0163 0.0144 0.0183
       em    all 10 0.0518 0.0148 0.1180
       em   real  2 0.0076 0.0064 0.0087
     comb    all 10 0.0478 0.0121 0.1123
     comb   real  2 0.0044 0.0028 0.0059
    const    all 10 0.1319 0.0663 0.2093
    const   real  2 0.0857 0.0810 0.0903

## 2. Alerts

                                             degraded_months  months_detected  chunk_sensitivity  ok_months  chunk_false_alarm  median_delay_chunks
chosen: CBPE drop > 0.05 OR hard data fault           7.0000           7.0000             0.9506     3.0000             0.2917               0.0000
textbook: any feature PSI > 0.2                       7.0000           7.0000             1.0000     3.0000             1.0000               0.0000
textbook: any KS/chi-square p < 0.05                  7.0000           7.0000             1.0000     3.0000             1.0000               0.0000
milestone-5 statistical: any family                   7.0000           7.0000             1.0000     3.0000             1.0000               0.0000
combined drop > 0.05                                  7.0000           7.0000             0.9753     3.0000             0.7917               0.0000
error-model drop > 0.05                               7.0000           7.0000             0.9877     3.0000             0.9583               0.0000

Chosen rule, share of chunks alerting per graded scenario-month:

                               alert_share  truth   cbpe  true_drop  degraded  heldout
scenario                month                                                         
base:concept_windows    5           1.0000 0.1727 0.4813     0.3805      True    False
base:covariate_age      5           0.5000 0.5080 0.5209     0.0453     False    False
base:covariate_os       5           0.1667 0.5145 0.5384     0.0388     False    False
base:dq_constant_credit 5           1.0000 0.3621 0.3891     0.1912      True    False
base:dq_missing_housing 5           1.0000 0.2545 0.2220     0.2988      True    False
base:dq_units_session   5           0.2500 0.5390 0.5389     0.0143     False    False
base:natural            5           1.0000 0.4630 0.4813     0.0903      True    False
base:prevalence_down    5           1.0000 0.4631 0.4533     0.0901      True    False
base:prevalence_up      5           0.5000 0.4641 0.5273     0.0892      True    False
variant_v:natural       5           0.9333 0.6907 0.7051     0.0810      True    False

## 3. Diagnosis (most frequent top-ranked feature per scenario-month)

                                                 top_psi                top_missing           top_out_of_range  constant_cols
scenario                month                                                                                                
base:concept_windows    5                    velocity_4w  prev_address_months_count               velocity_24h              0
base:covariate_age      5                    velocity_4w  prev_address_months_count               velocity_24h              0
base:covariate_os       5                    velocity_4w  prev_address_months_count               velocity_24h              0
base:dq_constant_credit 5              credit_risk_score  prev_address_months_count               velocity_24h              1
base:dq_missing_housing 5                 housing_status             housing_status               velocity_24h              1
base:dq_units_session   5      session_length_in_minutes  prev_address_months_count  session_length_in_minutes              0
base:natural            5                    velocity_4w  prev_address_months_count               velocity_24h              0
base:prevalence_down    5                    velocity_4w  prev_address_months_count               velocity_24h              0
base:prevalence_up      5                    velocity_4w  prev_address_months_count     intended_balcon_amount              0
variant_v:natural       5                    velocity_4w  prev_address_months_count     intended_balcon_amount              0

## 4. Actions, graded on the rest of each month after the first 3 chunks

`orig_keep` = original model and threshold; `orig_reset` = label-free threshold reset; `retrain_keep` = model retrained at the start of the month on released labels only (train on months <= m-3, calibrate on m-2). `released_recall` = original model's recall on month m-2, whose labels arrive at month m.

    model           scenario  month  act_reset  released_recall  act_retrain  orig_keep_recall  orig_keep_fpr  orig_reset_recall  orig_reset_fpr  retrain_keep_recall  retrain_keep_fpr
     base            natural      5       True              NaN        False            0.4693         0.0339             0.5393          0.0478               0.4693            0.0338
     base      covariate_age      5       True              NaN        False            0.5107         0.0410             0.5344          0.0474               0.5107            0.0408
     base       covariate_os      5       True              NaN        False            0.5440         0.0455             0.5643          0.0501               0.5440            0.0453
     base      prevalence_up      5       True              NaN        False            0.4438         0.0334             0.4831          0.0416               0.4438            0.0332
     base    prevalence_down      5       True              NaN        False            0.4780         0.0344             0.5698          0.0512               0.4780            0.0342
     base    concept_windows      5       True              NaN        False            0.1740         0.0374             0.2305          0.0525               0.1740            0.0372
     base dq_missing_housing      5       True              NaN        False            0.2593         0.0118             0.4972          0.0490               0.2593            0.0117
     base dq_constant_credit      5       True              NaN        False            0.3721         0.0202             0.5091          0.0460               0.3721            0.0202
     base   dq_units_session      5       True              NaN        False            0.5435         0.0518             0.5351          0.0490               0.5435            0.0515
variant_v            natural      5       True              NaN        False            0.6824         0.0372             0.7325          0.0480               0.6796            0.0364

Total cost over 10 graded scenario-months (review 10 per false positive, reset 2000, retrain 20000):

           never act  threshold reset (rule)  retrain every month  retrain (rule)  retrain (rule), else reset (rule)
loss 250     1457120                 1419040              1656100         1457120                            1419040
loss 1000    5090120                 4541290              5291350         5090120                            4541290
loss 4000   19622120                17030290             19832350        19622120                           17030290
