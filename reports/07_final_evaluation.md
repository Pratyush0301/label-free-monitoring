# Final evaluation, months 6-7 (milestone 7)

All settings frozen in `config.yaml` before the final run. A scenario-month is degraded when true recall at the frozen threshold is more than 0.05 below the reference half's realised recall (base 0.553, Variant V 0.772). Held-out scenarios (never run in development): ['covariate_income_low', 'concept_age_half'].

## 1. Estimation error (recall at the frozen threshold, original model)

    model             scenario  month   source  heldout  frauds  truth   cbpe     em   comb  cbpe_err  em_err  const_err  degraded
     base              natural      6     real    False    1450 0.4734 0.5280 0.5084 0.5182    0.0546  0.0350     0.0798      True
     base              natural      7     real    False    1428 0.5016 0.5134 0.5166 0.5150    0.0118  0.0150     0.0517      True
     base        covariate_age      7 injected    False     844 0.5254 0.5468 0.5477 0.5472    0.0214  0.0223     0.0279     False
     base         covariate_os      7 injected    False     908 0.5411 0.5674 0.5632 0.5653    0.0262  0.0220     0.0121     False
     base        prevalence_up      7 injected    False    1428 0.5021 0.5654 0.5634 0.5644    0.0633  0.0613     0.0512      True
     base      prevalence_down      7 injected    False     709 0.4963 0.4780 0.4848 0.4814   -0.0183 -0.0115     0.0570      True
     base      concept_windows      7 injected    False    1428 0.1936 0.5130 0.5164 0.5147    0.3195  0.3228     0.3597      True
     base   dq_missing_housing      7 injected    False    1428 0.2505 0.2416 0.3063 0.2740   -0.0089  0.0558     0.3028      True
     base   dq_constant_credit      7 injected    False    1428 0.4049 0.4372 0.4551 0.4462    0.0323  0.0502     0.1484      True
     base     dq_units_session      7 injected    False    1428 0.5744 0.5763 0.5049 0.5406    0.0018 -0.0695    -0.0212     False
     base covariate_income_low      7 injected     True     629 0.5003 0.4846 0.4917 0.4882   -0.0157 -0.0085     0.0530      True
     base     concept_age_half      7 injected     True    1428 0.4251 0.5129 0.5165 0.5147    0.0878  0.0914     0.1282      True
variant_v              natural      6     real    False    1668 0.3158 0.6091 0.5804 0.5948    0.2934  0.2646     0.4560      True
variant_v              natural      7     real    False     984 0.3215 0.6084 0.5735 0.5909    0.2869  0.2520     0.4503      True

Mean absolute error (95% bootstrap CI over scenario-months):

estimator months  n    mae     lo     hi
     cbpe    all 14 0.0887 0.0345 0.1477
     cbpe   real  4 0.1617 0.0332 0.2901
       em    all 14 0.0916 0.0445 0.1439
       em   real  4 0.1416 0.0250 0.2583
     comb    all 14 0.0894 0.0400 0.1451
     comb   real  4 0.1516 0.0291 0.2742
    const    all 14 0.1571 0.0790 0.2379
    const   real  4 0.2594 0.0658 0.4531

## 2. Alerts

                                             degraded_months  months_detected  chunk_sensitivity  ok_months  chunk_false_alarm  median_delay_chunks
chosen: CBPE drop > 0.05 OR hard data fault          11.0000          10.0000             0.8491     3.0000             0.0500               0.0000
textbook: any feature PSI > 0.2                      11.0000          11.0000             1.0000     3.0000             1.0000               0.0000
textbook: any KS/chi-square p < 0.05                 11.0000          11.0000             1.0000     3.0000             1.0000               0.0000
milestone-5 statistical: any family                  11.0000          11.0000             1.0000     3.0000             1.0000               0.0000
combined drop > 0.05                                 11.0000          10.0000             0.8491     3.0000             0.0500               0.0000
error-model drop > 0.05                              11.0000          10.0000             0.8208     3.0000             0.5000               0.0000

Chosen rule, share of chunks alerting per graded scenario-month:

                                 alert_share  truth   cbpe  true_drop  degraded  heldout
scenario                  month                                                         
base:concept_age_half     7           0.8000 0.4251 0.5129     0.1282      True     True
base:concept_windows      7           0.7000 0.1936 0.5130     0.3597      True    False
base:covariate_age        7           0.2000 0.5254 0.5468     0.0279     False    False
base:covariate_income_low 7           1.0000 0.5003 0.4846     0.0530      True     True
base:covariate_os         7           0.0000 0.5411 0.5674     0.0121     False    False
base:dq_constant_credit   7           1.0000 0.4049 0.4372     0.1484      True    False
base:dq_missing_housing   7           1.0000 0.2505 0.2416     0.3028      True    False
base:dq_units_session     7           0.0000 0.5744 0.5763    -0.0212     False    False
base:natural              6           0.4545 0.4734 0.5280     0.0798      True    False
                          7           1.0000 0.5016 0.5134     0.0517      True    False
base:prevalence_down      7           1.0000 0.4963 0.4780     0.0570      True    False
base:prevalence_up        7           0.0000 0.5021 0.5654     0.0512      True    False
variant_v:natural         6           1.0000 0.3158 0.6091     0.4560      True    False
                          7           1.0000 0.3215 0.6084     0.4503      True    False

## 3. Diagnosis (most frequent top-ranked feature per scenario-month)

                                                   top_psi                top_missing           top_out_of_range  constant_cols
scenario                  month                                                                                                
base:concept_age_half     7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:concept_windows      7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:covariate_age        7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:covariate_income_low 7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:covariate_os         7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:dq_constant_credit   7              credit_risk_score     intended_balcon_amount               velocity_24h              1
base:dq_missing_housing   7                 housing_status             housing_status               velocity_24h              1
base:dq_units_session     7      session_length_in_minutes     intended_balcon_amount  session_length_in_minutes              0
base:natural              6                    velocity_4w  prev_address_months_count               velocity_24h              0
                          7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:prevalence_down      7                    velocity_4w     intended_balcon_amount               velocity_24h              0
base:prevalence_up        7                    velocity_4w     intended_balcon_amount               velocity_24h              0
variant_v:natural         6                    velocity_4w  prev_address_months_count               velocity_24h              0
                          7                    velocity_4w     intended_balcon_amount               velocity_24h              0

## 4. Actions, graded on the rest of each month after the first 3 chunks

`orig_keep` = original model and threshold; `orig_reset` = label-free threshold reset; `retrain_keep` = model retrained at the start of the month on released labels only (train on months <= m-3, calibrate on m-2). `released_recall` = original model's recall on month m-2, whose labels arrive at month m.

    model             scenario  month  act_reset  released_recall  act_retrain  orig_keep_recall  orig_keep_fpr  orig_reset_recall  orig_reset_fpr  retrain_keep_recall  retrain_keep_fpr
     base              natural      6       True           0.5902         True            0.4625         0.0421             0.4860          0.0467               0.4785            0.0427
     base              natural      7       True           0.4635         True            0.5036         0.0347             0.5579          0.0450               0.5774            0.0524
     base        covariate_age      7       True           0.4635         True            0.5139         0.0394             0.5449          0.0434               0.6254            0.0588
     base         covariate_os      7      False           0.4635         True            0.5447         0.0436             0.5363          0.0429               0.6117            0.0670
     base        prevalence_up      7      False           0.4635         True            0.5122         0.0346             0.5296          0.0393               0.5836            0.0553
     base      prevalence_down      7       True           0.4635         True            0.4979         0.0347             0.5588          0.0496               0.5630            0.0520
     base      concept_windows      7       True           0.4635         True            0.1830         0.0394             0.2133          0.0492               0.2315            0.0570
     base   dq_missing_housing      7       True           0.4635         True            0.2564         0.0110             0.4872          0.0444               0.3905            0.0236
     base   dq_constant_credit      7       True           0.4635         True            0.4131         0.0257             0.5397          0.0458               0.5186            0.0433
     base     dq_units_session      7       True           0.4635         True            0.5816         0.0535             0.5684          0.0491               0.6596            0.0784
     base covariate_income_low      7       True           0.4635         True            0.4920         0.0319             0.5640          0.0489               0.5440            0.0480
     base     concept_age_half      7       True           0.4635         True            0.4132         0.0362             0.4690          0.0485               0.4843            0.0534
variant_v              natural      6       True           0.7533         True            0.3186         0.0436             0.3506          0.0524               0.3148            0.0410
variant_v              natural      7       True           0.6915         True            0.3176         0.0463             0.3315          0.0540               0.3620            0.0627

Total cost over 14 graded scenario-months (review 10 per false positive, reset 2000, retrain 20000):

           never act  threshold reset (rule)  retrain every month  retrain (rule)  retrain (rule), else reset (rule)
loss 250     1936620                 1893060              2151300         2151300                            2151300
loss 1000    6848370                 6340560              6540300         6540300                            6540300
loss 4000   26495370                24130560             24096300        24096300                           24096300
