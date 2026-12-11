# Development evaluation (milestone 6, months 4-5 only)

Tolerance: a scenario-month is **degraded** when its true recall at the frozen threshold is more than 0.05 below the reference half's realised recall (base 0.553, Variant V 0.772). Truth is judged per scenario-month; a 10k chunk has about 115 frauds, too few for a stable recall.

Runs: `base/dev` (change from month 5, on top of month 5's real drop), `base/dev_onset4` (change from month 4, where there is no real drop), `variant_v/dev` (natural only). Untouched duplicate months are graded once.

## 1. Estimation error per scenario-month (recall at the frozen threshold)

            run           scenario  month   source  frauds  truth   cbpe     em   comb  cbpe_err  em_err  comb_err  const_err  degraded
       base/dev            natural      4     real    1452 0.5922 0.5746 0.5550 0.5648   -0.0176 -0.0371   -0.0273    -0.0389     False
       base/dev            natural      5     real    1411 0.4630 0.4813 0.4566 0.4689    0.0183 -0.0064    0.0059     0.0903      True
       base/dev      covariate_age      5 injected     806 0.5080 0.5209 0.4888 0.5049    0.0129 -0.0192   -0.0032     0.0453     False
       base/dev       covariate_os      5 injected     865 0.5145 0.5384 0.5066 0.5225    0.0238 -0.0080    0.0079     0.0388     False
       base/dev      prevalence_up      5 injected    1411 0.4641 0.5273 0.5022 0.5148    0.0632  0.0381    0.0507     0.0892      True
       base/dev    prevalence_down      5 injected     701 0.4631 0.4533 0.4329 0.4431   -0.0099 -0.0302   -0.0200     0.0901      True
       base/dev    concept_windows      5 injected    1411 0.1727 0.4813 0.4568 0.4691    0.3086  0.2840    0.2963     0.3805      True
       base/dev dq_missing_housing      5 injected    1411 0.2545 0.2220 0.2546 0.2383   -0.0325  0.0002   -0.0162     0.2988      True
       base/dev dq_constant_credit      5 injected    1411 0.3621 0.3891 0.3932 0.3912    0.0270  0.0311    0.0291     0.1912      True
       base/dev   dq_units_session      5 injected    1411 0.5390 0.5389 0.4469 0.4929   -0.0001 -0.0921   -0.0461     0.0143     False
base/dev_onset4      covariate_age      4 injected     908 0.6141 0.6191 0.5910 0.6051    0.0050 -0.0231   -0.0090    -0.0608     False
base/dev_onset4      covariate_age      5 injected     806 0.5090 0.5213 0.4889 0.5051    0.0123 -0.0201   -0.0039     0.0443     False
base/dev_onset4       covariate_os      4 injected     905 0.6171 0.6154 0.5948 0.6051   -0.0018 -0.0223   -0.0121    -0.0639     False
base/dev_onset4       covariate_os      5 injected     865 0.5164 0.5383 0.5065 0.5224    0.0219 -0.0099    0.0060     0.0369     False
base/dev_onset4      prevalence_up      4 injected    1452 0.5903 0.6118 0.5872 0.5995    0.0215 -0.0031    0.0092    -0.0370     False
base/dev_onset4      prevalence_up      5 injected    1411 0.4639 0.5272 0.5018 0.5145    0.0633  0.0379    0.0506     0.0893      True
base/dev_onset4    prevalence_down      4 injected     722 0.5757 0.5526 0.5348 0.5437   -0.0231 -0.0409   -0.0320    -0.0224     False
base/dev_onset4    prevalence_down      5 injected     701 0.4619 0.4531 0.4325 0.4428   -0.0088 -0.0294   -0.0191     0.0914      True
base/dev_onset4    concept_windows      4 injected    1452 0.2403 0.5746 0.5552 0.5649    0.3344  0.3149    0.3247     0.3130      True
base/dev_onset4    concept_windows      5 injected    1411 0.1737 0.4811 0.4565 0.4688    0.3075  0.2828    0.2951     0.3796      True
base/dev_onset4 dq_missing_housing      4 injected    1452 0.3208 0.2771 0.3229 0.3000   -0.0437  0.0022   -0.0208     0.2325      True
base/dev_onset4 dq_missing_housing      5 injected    1411 0.2547 0.2220 0.2547 0.2384   -0.0327  0.0001   -0.0163     0.2986      True
base/dev_onset4 dq_constant_credit      4 injected    1452 0.4550 0.4839 0.4901 0.4870    0.0289  0.0351    0.0320     0.0983      True
base/dev_onset4 dq_constant_credit      5 injected    1411 0.3627 0.3894 0.3931 0.3912    0.0267  0.0304    0.0286     0.1906      True
base/dev_onset4   dq_units_session      4 injected    1452 0.6554 0.6256 0.5417 0.5836   -0.0298 -0.1137   -0.0717    -0.1021     False
base/dev_onset4   dq_units_session      5 injected    1411 0.5380 0.5386 0.4467 0.4927    0.0006 -0.0912   -0.0453     0.0153     False
  variant_v/dev            natural      4     real    1982 0.7521 0.7761 0.7525 0.7643    0.0240  0.0004    0.0122     0.0197     False
  variant_v/dev            natural      5     real    1342 0.6907 0.7051 0.6820 0.6936    0.0144 -0.0087    0.0028     0.0810      True

Mean absolute error over graded scenario-months (95% bootstrap CI over months; `const` = assume reference performance):

           mean_abs_error  ci_low  ci_high  worst
estimator                                        
cbpe               0.0541  0.0253   0.0953 0.3344
em                 0.0576  0.0296   0.0962 0.3149
comb               0.0534  0.0258   0.0932 0.3247
const              0.1234  0.0851   0.1665 0.3805

Real (not injected) months only, mean absolute error: cbpe 0.0186, em 0.0132, comb 0.0121, const 0.0575

## 2. Alert rules (chunk level, graded against the month-level truth)

`chunk_sensitivity` = share of chunks alerting in degraded months; `chunk_false_alarm` = share alerting in months that are not degraded; `median_delay_chunks` = chunks into a degraded month before the first alert (0 = first).

                                         degraded_months  months_detected  chunk_sensitivity  ok_months  chunk_false_alarm  median_delay_chunks
textbook: any feature PSI > 0.2                  15.0000          15.0000             1.0000    13.0000             1.0000               0.0000
textbook: any KS/chi-square p < 0.05             15.0000          15.0000             1.0000    13.0000             1.0000               0.0000
milestone-5 statistical: any family              15.0000          15.0000             1.0000    13.0000             1.0000               0.0000
milestone-5 statistical: performance             15.0000          14.0000             0.9253    13.0000             0.5254               0.0000
CBPE drop > 0.05                                 15.0000          14.0000             0.8736    13.0000             0.1356               0.0000
error-model drop > 0.05                          15.0000          14.0000             0.9138    13.0000             0.4322               0.0000
combined drop > 0.05                             15.0000          14.0000             0.9023    13.0000             0.3305               0.0000
combined drop > 0.05, rolling 3                  15.0000          14.0000             0.8736    13.0000             0.3136               0.0000
combined drop > 0.05 OR hard data fault          15.0000          14.0000             0.9023    13.0000             0.3305               0.0000
CBPE drop > 0.05 OR hard data fault              15.0000          14.0000             0.8736    13.0000             0.1356               0.0000

Alert tolerance sweep (truth tolerance fixed at 0.05):

                              degraded_months  months_detected  chunk_sensitivity  ok_months  chunk_false_alarm  median_delay_chunks
CBPE drop > 0.03 OR hard              15.0000          14.0000             0.9138    13.0000             0.3220               0.0000
combined drop > 0.03 OR hard          15.0000          14.0000             0.9253    13.0000             0.4661               0.0000
CBPE drop > 0.05 OR hard              15.0000          14.0000             0.8736    13.0000             0.1356               0.0000
combined drop > 0.05 OR hard          15.0000          14.0000             0.9023    13.0000             0.3305               0.0000
CBPE drop > 0.08 OR hard              15.0000          13.0000             0.7529    13.0000             0.0169               0.0000
combined drop > 0.08 OR hard          15.0000          13.0000             0.7989    13.0000             0.1441               0.0000

Chosen rule (CBPE drop OR hard data fault), share of chunks alerting per graded scenario-month:

                                          alert_share  truth   cbpe  true_drop  degraded
scenario                           month                                                
base/dev:concept_windows           5           1.0000 0.1727 0.4813     0.3805      True
base/dev:covariate_age             5           0.5000 0.5080 0.5209     0.0453     False
base/dev:covariate_os              5           0.1667 0.5145 0.5384     0.0388     False
base/dev:dq_constant_credit        5           1.0000 0.3621 0.3891     0.1912      True
base/dev:dq_missing_housing        5           1.0000 0.2545 0.2220     0.2988      True
base/dev:dq_units_session          5           0.2500 0.5390 0.5389     0.0143     False
base/dev:natural                   4           0.0000 0.5922 0.5746    -0.0389     False
                                   5           1.0000 0.4630 0.4813     0.0903      True
base/dev:prevalence_down           5           1.0000 0.4631 0.4533     0.0901      True
base/dev:prevalence_up             5           0.5000 0.4641 0.5273     0.0892      True
base/dev_onset4:concept_windows    4           0.0000 0.2403 0.5746     0.3130      True
                                   5           1.0000 0.1737 0.4811     0.3796      True
base/dev_onset4:covariate_age      4           0.0000 0.6141 0.6191    -0.0608     False
                                   5           0.6667 0.5090 0.5213     0.0443     False
base/dev_onset4:covariate_os       4           0.0000 0.6171 0.6154    -0.0639     False
                                   5           0.3333 0.5164 0.5383     0.0369     False
base/dev_onset4:dq_constant_credit 4           1.0000 0.4550 0.4839     0.0983      True
                                   5           1.0000 0.3627 0.3894     0.1906      True
base/dev_onset4:dq_missing_housing 4           1.0000 0.3208 0.2771     0.2325      True
                                   5           1.0000 0.2547 0.2220     0.2986      True
base/dev_onset4:dq_units_session   4           0.0000 0.6554 0.6256    -0.1021     False
                                   5           0.2500 0.5380 0.5386     0.0153     False
base/dev_onset4:prevalence_down    4           0.0000 0.5757 0.5526    -0.0224     False
                                   5           1.0000 0.4619 0.4531     0.0914      True
base/dev_onset4:prevalence_up      4           0.0000 0.5903 0.6118    -0.0370     False
                                   5           0.1667 0.4639 0.5272     0.0893      True
variant_v/dev:natural              4           0.0000 0.7521 0.7761     0.0197     False
                                   5           0.9333 0.6907 0.7051     0.0810      True

## 3. Do the two estimators disagree when something is wrong?

Disagreement threshold = no-change quantile at the per-statistic alpha (base 0.0222, Variant V 0.0304).

                                          disagree_share
scenario                           month                
base/dev:concept_windows           5              0.5833
base/dev:covariate_age             5              1.0000
base/dev:covariate_os              5              1.0000
base/dev:dq_constant_credit        5              0.1667
base/dev:dq_missing_housing        5              0.7500
base/dev:dq_units_session          5              1.0000
base/dev:natural                   4              0.5385
                                   5              0.5833
base/dev:prevalence_down           5              0.5000
base/dev:prevalence_up             5              0.5000
base/dev_onset4:concept_windows    4              0.3077
                                   5              0.7500
base/dev_onset4:covariate_age      4              0.8333
                                   5              0.8333
base/dev_onset4:covariate_os       4              0.1667
                                   5              0.8333
base/dev_onset4:dq_constant_credit 4              0.0000
                                   5              0.0000
base/dev_onset4:dq_missing_housing 4              1.0000
                                   5              0.9167
base/dev_onset4:dq_units_session   4              1.0000
                                   5              1.0000
base/dev_onset4:prevalence_down    4              0.3846
                                   5              0.5000
base/dev_onset4:prevalence_up      4              0.5000
                                   5              0.6667
variant_v/dev:natural              4              0.0000
                                   5              0.0000

## 4. Diagnosis: which feature the drift and data-quality statistics point to

                                                        top_missing              top_out_of_range                    top_psi  constant_cols  max_missing_inc
scenario                           month                                                                                                                    
base/dev:concept_windows           5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1816
base/dev:covariate_age             5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1914
base/dev:covariate_os              5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1826
base/dev:dq_constant_credit        5      prev_address_months_count                  velocity_24h          credit_risk_score              1           0.1816
base/dev:dq_missing_housing        5                 housing_status                  velocity_24h             housing_status              1           1.0000
base/dev:dq_units_session          5      prev_address_months_count     session_length_in_minutes  session_length_in_minutes              0           0.1816
base/dev:natural                   4      prev_address_months_count     session_length_in_minutes                velocity_4w              0           0.0802
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1816
base/dev:prevalence_down           5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1807
base/dev:prevalence_up             5      prev_address_months_count        intended_balcon_amount                velocity_4w              0           0.1831
base/dev_onset4:concept_windows    4      prev_address_months_count     session_length_in_minutes                velocity_4w              0           0.0811
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1816
base/dev_onset4:covariate_age      4      prev_address_months_count     prev_address_months_count                velocity_4w              0           0.0991
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1914
base/dev_onset4:covariate_os       4         intended_balcon_amount     session_length_in_minutes                velocity_4w              0           0.0899
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1826
base/dev_onset4:dq_constant_credit 4      prev_address_months_count     session_length_in_minutes          credit_risk_score              1           0.0818
                                   5      prev_address_months_count                  velocity_24h          credit_risk_score              1           0.1816
base/dev_onset4:dq_missing_housing 4                 housing_status     session_length_in_minutes             housing_status              1           1.0000
                                   5                 housing_status                  velocity_24h             housing_status              1           1.0000
base/dev_onset4:dq_units_session   4      prev_address_months_count     session_length_in_minutes  session_length_in_minutes              0           0.0809
                                   5      prev_address_months_count     session_length_in_minutes  session_length_in_minutes              0           0.1816
base/dev_onset4:prevalence_down    4      prev_address_months_count     session_length_in_minutes                velocity_4w              0           0.0792
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1807
base/dev_onset4:prevalence_up      4         intended_balcon_amount          bank_branch_count_8w                velocity_4w              0           0.0821
                                   5      prev_address_months_count                  velocity_24h                velocity_4w              0           0.1831
variant_v/dev:natural              4         intended_balcon_amount  current_address_months_count                velocity_4w              0           0.0677
                                   5      prev_address_months_count        intended_balcon_amount                velocity_4w              0           0.1401

## 5. Label-free action: reset the threshold after the first 3 chunks of a month

The new threshold gives an *estimated* 5% FPR on the observed chunks (combined estimator). It is applied to the rest of the month and graded on the true labels. Rule: act when the expected cost of fraud missed because of the estimated drop exceeds the action cost (`retrain_decision`). Costs are assumptions: review 10 per false positive, action 2000.

            run           scenario  month  est_drop  keep_recall  reset_recall  keep_fpr  reset_fpr
       base/dev            natural      4    0.0118       0.5835        0.5641    0.0529     0.0494
       base/dev            natural      5    0.1133       0.4693        0.5393    0.0339     0.0478
       base/dev      covariate_age      5    0.0764       0.5107        0.5344    0.0410     0.0474
       base/dev       covariate_os      5    0.0642       0.5440        0.5643    0.0455     0.0501
       base/dev      prevalence_up      5    0.0648       0.4438        0.4831    0.0334     0.0416
       base/dev    prevalence_down      5    0.1404       0.4780        0.5698    0.0344     0.0512
       base/dev    concept_windows      5    0.0938       0.1740        0.2305    0.0374     0.0525
       base/dev dq_missing_housing      5    0.3477       0.2593        0.4972    0.0118     0.0490
       base/dev dq_constant_credit      5    0.1889       0.3721        0.5091    0.0202     0.0460
       base/dev   dq_units_session      5    0.0901       0.5435        0.5351    0.0518     0.0490
base/dev_onset4      covariate_age      4   -0.0290       0.5885        0.5177    0.0648     0.0485
base/dev_onset4      covariate_age      5    0.0768       0.5101        0.5402    0.0417     0.0485
base/dev_onset4       covariate_os      4   -0.0358       0.6123        0.5132    0.0689     0.0500
base/dev_onset4       covariate_os      5    0.0462       0.5202        0.5392    0.0448     0.0484
base/dev_onset4      prevalence_up      4   -0.0187       0.5774        0.5462    0.0536     0.0462
base/dev_onset4      prevalence_up      5    0.0738       0.4679        0.5121    0.0354     0.0453
base/dev_onset4    prevalence_down      4    0.0336       0.5825        0.5772    0.0527     0.0506
base/dev_onset4    prevalence_down      5    0.1205       0.4380        0.5291    0.0341     0.0508
base/dev_onset4    concept_windows      4    0.0136       0.2433        0.2369    0.0573     0.0535
base/dev_onset4    concept_windows      5    0.0863       0.1675        0.2086    0.0372     0.0500
base/dev_onset4 dq_missing_housing      4    0.3005       0.3254        0.5263    0.0180     0.0490
base/dev_onset4 dq_missing_housing      5    0.3301       0.2645        0.5009    0.0113     0.0486
base/dev_onset4 dq_constant_credit      4    0.0849       0.4596        0.5422    0.0335     0.0475
base/dev_onset4 dq_constant_credit      5    0.1768       0.3563        0.4971    0.0206     0.0475
base/dev_onset4   dq_units_session      4   -0.0103       0.6562        0.5646    0.0733     0.0503
base/dev_onset4   dq_units_session      5    0.1041       0.5469        0.5469    0.0524     0.0516
  variant_v/dev            natural      4    0.0100       0.7590        0.7400    0.0526     0.0474
  variant_v/dev            natural      5    0.0742       0.6824        0.7325    0.0372     0.0480

Total cost over 28 graded scenario-months, by assumed loss per missed fraud:

              never    always      rule  times_acted
loss 250    4068640   3998710   3975950           24
loss 1000  13850890  12820960  12646700           24
loss 4000  52979890  48109960  47329700           24
