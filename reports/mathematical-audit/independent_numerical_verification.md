# Independent numerical verification

## Reference derivation from Chapter 3

Authority is the active Chapter 3 and notation table at thesis revision `059f00b`. Figure 3.1 feeds the update loop back into subspace sampling, exits to one PSO per retained group, then constructs the ensemble before testing. The following expectations were written from those sources before this review opened the production methods or their tests.

1. **3.1–3.3.** Pool occurrences within each class, add α to every vocabulary column and divide by the class token total plus dα. Estimate π separately from document counts. For each class, discard it and mix the *other* conditional laws in proportion to their sample counts. For a single feature this gives two Bernoulli laws on “this token” and “another token”. Sum their directed KLs across classes with unit outer weights. Identical class token laws give exactly zero even for unequal class sizes.
2. **3.4–3.6.** With positive total score, combine the score shares with ε/d. For a zero total the formula itself is undefined. A uniform fallback respects feature symmetry. The probability of an ordered draw is the product of successive weight shares over remaining features. Add the probabilities of all orders for the unordered set. With weights (1,2,3), the set {0,1} has mass (1/6)(2/5)+(2/6)(1/4)=3/20. The other two masses are 4/15 and 7/12.
3. **3.7–3.9.** Restrict counts to S before taking each smoothed row sum. Classify by maximizing π times the product of selected conditional probabilities raised to the observed counts. Taking logs preserves the ordering. A zero vector chooses the largest prior. Within each group select an accuracy maximizer on Dsearch. The equation permits multiple maximizing indices.
4. **3.10–3.13.** Divide winner inclusion counts by G, so their sum is m. Compare strictly to C₀/log d, replace values at or below threshold by C₀/d, and normalize once. Adjacent probability vectors have L1 distance at most 2. An above-tolerance round clears the streak. Stop at the first completed streak or the cap and retain exactly the last G sets.
5. **3.14–3.16.** Independently divide one vector of M uniforms and each of M vectors of m uniforms by its own sum. Every entry is positive. The ambient dimension is M(1+m), with M+1 linear sum constraints and Mm−1 free dimensions. A normalized uniform vector is generally not Dirichlet(1). For a two-coordinate block, P(U₁/(U₁+U₂)<1/4)=P(U₁<U₂/3)=1/6.
6. **3.17–3.19.** Score initial positions on Dsearch. For every particle use the same generation's saved bests and two independent scalar learning draws, one per term. Repair out-of-range velocity coordinates first. An invalid tentative position regenerates the whole particle. For a valid move divide each probability block by its own sum. Evaluate all repaired particles and update personal records only for strict improvements. A global maximizer of those histories cannot lose fitness. After I updates the count is Np(1+I), per subspace. Equal scores alone cannot imply identical positions.
7. **3.20.** Compare integer counts of member class predictions, breaking vote ties with a predefined class order. Confidence and Dsearch fitness give no extra votes. With class order A,B,C the three votes C,A,B return A.

### Hand-counted fixture

Use three classes with sample multiplicities (3,2,1), aggregated counts (4,1,0), (0,2,2), (1,0,3) and α=1. Equation 3.1 gives priors (1/2,1/3,1/6) and token laws (5,2,1)/8, (1,3,3)/7, (2,1,4)/7. For column 0 the three excluded-class mixtures are 4/21, 121/224 and 121/280 respectively. For example, excluding A gives (2×1/7+1×2/7)/3=4/21. On S=(0,2), the three new conditionals are (5,1)/6, (1,3)/4, (2,4)/6. On selected counts (0,2) the unnormalized posterior scores are 1/72, 3/16 and 2/27, giving class B.

## Independent comparisons

The [reference code](../../tests/math_audit_reference.py) accumulates integers, computes exact rational probabilities and direct leave-one-class-out mixtures, then evaluates logarithms with 70-digit Decimal arithmetic. For small MNB examples it compares probability products before taking logs. Its scalar swarm uses Python loops and independent score evaluation. It shares the seeded NumPy random stream with production so the two implementations receive the same variates. The small fixture for (3.9) uses observed draws as inputs to a separate winner/weight calculation. The sampling law itself is tested by exhaustive enumeration.

| Quantity | Independent value | Production comparison |
|---|---|---|
| Excluded-class token probabilities, by column, class order A,B,C | (4/21,121/224,121/280), (1/3,25/112,9/28), (10/21,53/224,69/280) | Composite JMH result agrees. The production function only returns scores |
| JMH of three columns | 0.843510456957, 0.204935945460, 0.609600166698 | Relative tolerance 2×10⁻¹⁴, zero absolute tolerance |
| Initial weights, ε=.2 | .47365666, .16554734, .36079600 | Same values to displayed precision |
| Candidate scores on selected counts (0,2) | .0138888889, .1875, .0740740741 | Exponentiated sparse log scores agree within 10⁻¹⁵ absolute tolerance |
| q after first two distinct winners {0,1}, {1,2} | r=(.5,1,.5), q=(.25,.50,.25) for C₀=.3,d=3 | All entries exceed threshold .27307. L1 change .6689053 |
| Final streak and winners, seed 123 | L1 changes .6689053,.4523810,.4523810,0,.4523810,0,0. Streak 0,0,0,1,0,1,2 | Stops at T=7, cap 8. Both final winners {0,1}. Final q=(10,10,1)/21 |
| Normalized-uniform row with two entries | Probability of first entry below .25 is 1/6. Expected count 500 out of 3,000 independent pairs | Seed 819 gives 535, about 1.71 binomial standard deviations. Existing prescribed-draw tests also verify the algebra |

### PSO transition, by hand and by full trajectory

With z=(.2,.3,.4), v=(.1,−.2,.3), p=(.3,.5,.7), g=(.4,.4,.4), c₁ρ₁=.5, c₂ρ₂=.1, equation 3.19 gives (.16,−.07,.42) before repair. These three entries illustrate the component calculation. For a probability block (.5,.5), a repaired speed (.2,0) produces (.7,.5)/1.2=(7/12,5/12). At a bound of .1, a candidate speed of +.1 is retained. In a separate boundary case with bound 1, a raw trial coordinate exactly 0 or 1 triggers full regeneration. These cases have explicit numerical assertions in `tests/test_pso.py`.

The independent trajectory uses three classes in declared order (9,2,15), reversed physical feature indices (2,0), six search rows, Np=5, Imax=5, c₁=.7, c₂=1.4, vmax=.18 and seed 42. Fitness is the exact number of correct hard labels divided by six. Every array of current and personal-best scores in all six generations matched. Final positions, velocities and personal histories agreed within 10⁻¹⁴ absolute tolerance.

| Step | Current correct counts in particle order | Best historical correct | Redrawn coordinates | Whole resets | Cumulative fitness calls |
|---:|---|---:|---:|---:|---:|
| 0 | 3,1,1,2,2 | 3 | 0 | 0 | 5 |
| 1 | 1,2,2,4,0 | 4 | 15 | 2 | 10 |
| 2 | 3,2,2,1,0 | 4 | 11 | 1 | 15 |
| 3 | 3,1,3,2,2 | 4 | 23 | 3 | 20 |
| 4 | 4,2,3,2,1 | 4 | 19 | 1 | 25 |
| 5 | 2,2,3,2,2 | 4 | 12 | 1 | 30 |

At step 2 particle 3 scores only 1/6, yet its 4/6 historical position survives. At step 4 particle 0 attains 4/6 and becomes the first-index maximizer. This distinguishes preserving the best *value* from always retaining the same global-best *vector*.

### Frozen records

The saved-fold checker reads the fingerprinted inputs, archived splits, weights, model parameters and predictions. It independently counts each class's tokens on seven evenly spaced Dfit columns plus the minimal and maximal saved q columns per fold. It computes the direct excluded-class mixture and 60-digit KL. To eliminate the unknown full-vocabulary score sum, it compares the normalized panel of s with the normalized panel of q−ε/d. There were 45 column/fold pairs per dataset. Maximum absolute share errors were 5.15×10⁻¹⁴ or less for 20News and 1.05×10⁻¹³ or less for LSU. This is a panel check, not a certification of every feature's relative error.

Direct fitted-parameter scoring on Dsearch reproduced all 30 final members' saved best accuracies. A separate dense selected-column log scorer and hard-ballot tally on Dtest reproduced every one of the 18,828 document and 9,103 LSU saved predictions and both tie totals. Reconstructing histories from recorded fitness scores is a separate check from recomputing finalists' fitness. The [boundary analysis](pso_boundary_analysis.md) gives their respective evidentiary limits.
