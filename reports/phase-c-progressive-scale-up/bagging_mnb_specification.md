# S0 provisional Bagging specification

The December 11 manuscript, active Second Chapter near line 109 and Third Chapter near line 307, specifies a presence contingency table and a shared selection before replacement sampling. See Madasu and Elango, [Efficient Feature Selection Techniques for Sentiment Analysis](https://doi.org/10.1007/s11042-019-08409-z), [author version](https://arxiv.org/pdf/1911.00288) §§3.3.2, 3.4.4 and 3.5.1. The class-frequency weighting follows §3.3.2. Count-valued MNB adapts the binary-input reference. The missing-class convention, tie order, G, m, data access and bootstrap sizes below are proposed protocol choices pending Q08. This is not a paper reproduction.

## One ranking before resampling

Work on the Dfit vocabulary, in ascending original column order. The primary labeled pool pools Dfit and Dsearch. For each feature j and class c count samples in a 2 × 2 table with rows class c and remaining classes, columns present (positive count) and absent. If N rows include n class members, t positive samples and a positive class members, the four cells are a, n−a, t−a and N−n−t+a. Expected counts are products of margins divided by N. Pearson's uncorrected sum of squared residuals over expected counts equals

    X²(c,j) = N (N a − n t)² / [n (N−n) t (N−t)].
    score(j) = Σ_c (n_c / N) X²(c,j).

Return zero for a zero margin. This assigns zero to constant columns. Rank descending, ties by ascending Dfit index. Keep exactly m, including zero scores if needed. Use all Dfit columns for B01. B02 uses the same selected columns in every bootstrap. Raw-count sklearn chi2 would answer a different question.

## Fitting and voting

For member g, draw N row indices independently with replacement from the permitted N rows. Use an unstratified sample, including duplicate rows. Match B01/B02 indices by the independent stream [root, 701, g]. For bootstrap class counts b and feature occurrence totals h on K selected columns, use (b_c + 1)/(N + M) and (h_cj + 1)/(Σ_k h_ck + K). A class missing in a bootstrap therefore has a positive prior and a uniform conditional row. No redraw or removal. Score all M classes by log prior plus count-weighted log conditionals. Every basic model contributes one vote. Both score and vote ties take the earliest Dfit class. Stream models one at a time.

B03 uses all pooled fitting rows without bootstrap, empirical priors and add-one conditional smoothing. B04 is the P01 adaptive fitted control using Dfit only, with selection informed by Dsearch. P02 fits all rows on Dsearch and varies priors. The optional Dfit Bagging controls B01F/B02F distinguish data access. BAG uses a separately declared m and G for an independently specified B02 development comparator. Its settings require explicit selection, and use of Dvalidation for selection is tuning. No independent evaluation is claimed.
