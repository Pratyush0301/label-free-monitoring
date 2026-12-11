# Scenario sanity check (milestone 4, development months only)

Month 4 is untouched in every scenario; injected changes start in month 5. Metrics use labels after the fact: they are the truth the monitor is graded on. `score_psi` is the PSI of the model's scores against the reference half of month 3. Frozen threshold = 5% FPR on the calibration half of month 3.

    model           scenario   source  month   rows  chunks  fraud_rate  mean_score  score_psi  flag_rate  recall_frozen  fpr_frozen  recall_at_5fpr    auc
     base            natural     real      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base            natural     real      5 119323      12      0.0118      0.0074     0.0145     0.0390         0.4635      0.0339          0.5393 0.8936
     base      covariate_age injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base      covariate_age injected      5  59661       6      0.0135      0.0086     0.0144     0.0474         0.5074      0.0411          0.5484 0.8913
     base       covariate_os injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base       covariate_os injected      5  59661       6      0.0145      0.0092     0.0232     0.0513         0.5168      0.0445          0.5434 0.8939
     base      prevalence_up injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base      prevalence_up injected      5  59662       6      0.0236      0.0082     0.0116     0.0438         0.4635      0.0337          0.5393 0.8939
     base    prevalence_down injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base    prevalence_down injected      5 118613      12      0.0059      0.0070     0.0166     0.0365         0.4636      0.0339          0.5449 0.8974
     base    concept_windows injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base    concept_windows injected      5 119323      12      0.0118      0.0074     0.0145     0.0390         0.1743      0.0374          0.2176 0.7344
     base dq_missing_housing injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base dq_missing_housing injected      5 119323      12      0.0118      0.0045     0.0770     0.0144         0.2544      0.0115          0.4982 0.8781
     base dq_constant_credit injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base dq_constant_credit injected      5 119323      12      0.0118      0.0053     0.0571     0.0245         0.3643      0.0204          0.5237 0.8892
     base   dq_units_session injected      4 127691      13      0.0114      0.0099     0.0091     0.0592         0.5902      0.0531          0.5778 0.9078
     base   dq_units_session injected      5 119323      12      0.0118      0.0104     0.0767     0.0576         0.5386      0.0518          0.5344 0.8920
variant_v            natural     real      4 126368      13      0.0157      0.0144     0.0063     0.0642         0.7533      0.0532          0.7407 0.9533
variant_v            natural     real      5 147496      15      0.0091      0.0099     0.0278     0.0433         0.6915      0.0374          0.7474 0.9512
