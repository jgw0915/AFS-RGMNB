# Preliminary findings by research question

[Case-level results](smoke/results.csv) · [P05 differences](smoke/paired.csv) · [report](smoke/AFS-RGMNB_Phase_C_規模擴增與Bagging比較實驗報告.xlsx) sheets 01 and 04–08. All rows below are **unit 101, root 42 only**, one case per row. Accuracy is Dvalidation. Build times exclude prediction. S5 supplies the common reference settings, S1 the larger subspace. These smoke runs cannot estimate generalization or stability.

|Dataset and case prefix|m|B01|B02|BAG|P01|P05|P05 − B01 pp|P05 − B02 pp|Build seconds B01 / B02 / P05|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
|20News S5 5e630dd0|128|85.28%|58.33%|73.94%|40.45%|39.35%|−45.93|−18.98|0.055 / 0.046 / 4.010|
|20News S1 53471258|256|85.28%|68.00%|73.94%|56.33%|52.74%|−32.54|−15.25|0.055 / 0.049 / 7.302|
|LSU S5 6979e5ac|128|72.87%|36.81%|66.89%|70.30%|61.57%|−11.29|+24.76|0.327 / 0.229 / 6.526|
|LSU S1 83b733de|256|72.87%|52.94%|66.89%|73.91%|63.47%|−9.39|+10.53|0.350 / 0.215 / 10.051|

**RQ1–2.** No P05 win over ordinary Bagging or the separate BAG reference. Both LSU comparisons favor P05 against matched B02. Both 20News comparisons favor B02. B01 and B02 also ran in S0 ae7bafb3 and 48e67eda. Their reference accuracies agree with S5. This reuse of data is not replication.

**RQ3.** Moving from 128 to 256 coincided with higher validation accuracy but longer P05 builds on both datasets. The LSU advantage over matched B02 shrank. Feature time alone was 6.896 s and 8.740 s at 256. The two settings are taken from different stage panels with the same P05 rules and feature seed. Complete S1 is needed before selecting m.

**RQ4–6 and RQ8.** No controlled variation of G, L, Tmax, Np or Imax on local real data. All observed P05 runs reached four feature rounds. No conclusion about scaling those factors.

**RQ7.** Full minus inertia only was −0.03 pp on 20News and −0.19 pp on LSU at the reference settings. Against equal-budget independent search the differences were +0.83 and −1.14 pp at 128, then −0.27 and +0.57 pp at 256. P05 minus P03 was +1.69 and −0.66 pp at 128, then 0 and +0.09 pp at 256. No consistent optimization benefit.

**RQ9.** P01 beat P05 in all four paired cases. On LSU at m=256, P01 even exceeded B01 by 1.04 pp. P05 attained higher Dsearch accuracy than P01 there (77.66% versus 76.65%) but lower validation accuracy (63.47% versus 73.91%). Conditional estimation on Dsearch and stochastic priors change together. Causal attribution is unresolved.

**RQ10.** Six verified desktop cases, 60 method rows. Local process peaks reached 341.50 MiB. [Host validation](server_compatibility_validation.md) remains open. Confidence is high for recorded arithmetic on these inputs and low for transferring effects to other splits or hosts.
