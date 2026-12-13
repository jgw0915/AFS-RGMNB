# Observation log

All identifiers refer to [status](smoke/status.csv), [measurements](smoke/results.csv), [paired contrasts](smoke/comparisons.csv), [search diagnostics](smoke/diagnostics.csv) and [resource samples](smoke/engineering.csv). These are development observations, each requiring follow-up.

|ID and stage|Question and evidence|Interpretation, alternative and next check|
|---|---|---|
|C01 S0|RQ1–2. ae7bafb3 and 48e67eda give B01 85.28% and 72.87%. B02 gives 58.33% and 36.81%.|A narrow shared ranking may lose useful features. Class weighting or cohort effects could also matter. Compare larger independently configured budgets.|
|C02 S1 vs S5|RQ3. 20News P05 union 201→407, mean member accuracy 35.08%→47.14%, ties 34.56%→17.58%. LSU union 200→410, member accuracy 60.34%→62.02%, ties 7.31%→4.08%.|Broader coverage coincided with higher accuracy. Different subsets can alter both quality and correlation. Run full S1 then vary G separately.|
|C03 S5|RQ7. P05 redraw 115/207000 and 99/318750, resets 5/750 and 0/750. All six winners came from movement. Intended versus actual displacement cosine about 0.0003 and −0.1305.|Rare redraw and movement winners still failed to beat inertia. Simplex normalization may dominate direction. Repeat before changing Q07.|
|C04 S1|RQ7–9. P05 resets 2/750 and 1/750. On LSU two of three winners remained initial. P02 beat P05 by 1.66 pp on 20News and lost by 1.33 pp on LSU.|A favorable class pair or prior vector could drive a single run. Keep prior-only and fitted controls.|
|C05 S1|RQ9. 83b733de shows P05 higher Dsearch accuracy and 10.44 pp lower validation than P01.|Search reuse could explain this reversal. Extra fitting data and class mix may also matter. Check replication and independent evaluation.|
|C06 timing review|RQ10. The original adaptive kernel sum omitted reweighting and stopping. Original receipts and first report remain recoverable at 80d1f91. Revised timing at 2d919cd replayed six cases in separate storage. All 60 non-time measurements agreed.|Only active-v2 enters the current report. Do not combine timings or count the replay twice.|
|C07 interruption|RQ10. A one-second cooperative limit on the first 20News S1 run left one interrupted case and one pending case. Resume completed both. Synthetic tests also interrupt after a member.|Abrupt host loss can cost the current group. Verify recovery policies on the lab host.|
