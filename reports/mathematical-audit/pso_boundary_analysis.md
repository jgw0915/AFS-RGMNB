# Why the swarm resets

**The archived LSU run spent 3,598 of 3,750 particle moves regenerating a model.** Its final members came from two initial draws and thirteen resets. None of the 152 accepted moves supplied a winning member. The 20News run had 2,764 accepted moves and three of its fifteen winners came from these moves. The counts describe search on the frozen Dsearch partitions.

## Archived observations and verification

| Frozen quantity across five folds | 20Newsgroups | LSU Family |
|---|---:|---:|
| Classes M, features m, ambient D=M(1+m) | 20, 128, 2,580 | 169, 128, 21,801 |
| Coordinate redraws / candidate coordinates | 9,458,046 / 9,675,000 (97.76%) | 80,638,561 / 81,753,750 (98.64%) |
| Whole resets / particle moves | 986 / 3,750 (26.29%) | 3,598 / 3,750 (95.95%) |
| Resets at steps 1,2,3,4,5, each out of 750 | 268,217,185,153,163 | 718,718,727,712,723 |
| Strict personal improvements, reset / accepted | 417 / 150 | 1,019 / 2 |
| Strict increases in the swarm best, winning particle reset / accepted | 14 / 3 | 20 / 0 |
| Final winners from initialization / reset / accepted move | 3 / 9 / 3 | 2 / 13 / 0 |
| Swarms exceeding the best score among all their initial and reset draws | 3 / 15 | 0 / 15 |
| Swarms improving on initialization, mean best-score increase across all 15 | 12 / 15, +0.823 pp | 12 / 15, +1.153 pp |

Equation 3.19 and the boundary prose are implemented in `methods/pso.py:_move_swarm`. Denominators exclude initialization. Each dataset has 15 swarms × 5 updates × 50 particles and another 750 initialization fitness calls. A coordinate redrawn in a subsequently discarded particle still counts. The fresh position and velocity generated at reset do not count as repairs of all D candidate speeds.

The [history reconstruction](../../tools/audit_swarm_history.py) consumes the stored seed, configuration and each generation's current fitness vector. It recomputes the previous leader, speeds, draws, reset mask, block normalization and personal-best updates. It matches all 150 update-level repair counts, every recorded personal-best score and every coordinate of all 30 serialized winning particles **exactly**. Improvement attribution uses the selected first maximizer when several particles improve to the same value. The reconstruction conditions on recorded intermediate fitness. An independent count-based check recomputes final member fitness and predictions. This comparison against realized fresh draws does not estimate what a different optimizer would have sampled.

## Velocity redraws and whole-particle failures are different events

Let a=vmax, d₁=p−z and d₂=g−z for one coordinate. Equation 3.19 proposes Y=.9v+c₁r₁d₁+c₂r₂d₂. Conditional on the actual v,d₁,d₂, the redraw probability is the area in the unit (r₁,r₂) square for which |Y|>a. The *same* two draws apply to all coordinates of that particle. At initialization d₁=0. For example, with v=0 and d₂≠0 the redraw probability is max(0,1−a/(c₂|d₂|)). With zero displacements and |v|≤a, no speed needs repair. With d₁,d₂ of opposite signs partial cancellation is possible. Equal D alone gives no redraw probability.

For a fresh independent velocity v uniform on [−a,a], condition instead on the realized displacement term h=c₁r₁d₁+c₂r₂d₂. The probability of retaining the speed is the length of the intersection of [h−.9a,h+.9a] and [−a,a], divided by 1.8a. Large coherent displacement relative to a can therefore replace most of the intended direction with symmetric noise. Later v and the historical bests are dependent, so this fresh-velocity formula is conditional on an assumption that need not persist.

After speed repair, any coordinate crossing the raw open unit interval triggers one reset. For fixed z and an independent redraw V uniform on [−a,a], its crossing probability is

```text
h(z,a) = ((a−z)₊ + (a−(1−z))₊)/(2a).
```

**Exact conditional formula.** Fix the swarm state, scalar draws and candidate speeds. If a retained speed takes any coordinate outside (0,1), reset probability is one. Otherwise, over the independent repairs at indices J, it is 1−∏ⱼ∈J(1−h(zⱼ,a)). This accounts for lower and upper crossings. With independent bounded kicks at *all* entries use every coordinate in the product. Averaging the product over the states gives the unconditional probability. Replacing it by a product of marginal averages would discard the simplex and shared-history dependence.

## Effect of block normalization

Under equation 3.15 a width-b block begins as Zᵢ=Uᵢ/(Uᵢ+S), where S is the sum of b−1 independent uniforms. For 0≤x≤1/b, xS/(1−x)≤1 and hence

```text
P(Zᵢ≤x) = E[P(Uᵢ ≤ xS/(1−x) | S)] = (b−1)x/[2(1−x)].
```

Thus the density at zero is (b−1)/2. For a fresh independent kick uniform on [−a,a], a≤1/b, the exact lower-crossing probability is the integral of this CDF from 0 to a divided by 2a, or (b−1)[−log(1−a)−a]/(4a). Its leading term is (b−1)a/8. For b≥3 and small a the upper crossing is of higher order. Indeed for small x the event Zᵢ>1−x requires all b−1 other uniforms to sum to less than xUᵢ/(1−x). Their simplex volume gives tail probability (x/(1−x))^(b−1)/b!. For b=2 upper and lower hazards are symmetric and both matter.

There is one width-M block and M width-m blocks. With M,m≥3, fresh normalized-uniform positions, a small relative to both 1/M and 1/m, and independent symmetric uniform kicks, the mean number of violations and a rare-event approximation are

```text
λ ≈ a [M(M−1) + M m(m−1)] / 8
P(any violation) ≈ 1−exp(−λ).
```

Linearity of expectation needs no independence among the coordinates. The Poisson step does require sufficiently weak clustering of rare events. Coordinates in a block share a denominator. A formula such as 1−(1−p)^D is exact only for independent equal-risk violations. At a=10⁻⁵, λ=.406875 and 3.46957 respectively. The predicted **fresh kick** reset rates are 33.43% and 96.89%. The corresponding archived *first* steps are 35.73% and 95.73%. Later 20News steps fall as low as 20.40%. Treating the formula as an exact five-step forecast would overstate its scope.

On a valid move from a normalized block z, let v′ be the repaired speed and t=Σv′. The actual displacement in coordinate i is (v′ᵢ−zᵢt)/(1+t). The division couples all coordinates and can change the magnitude or sign of the effective step. Production carries v′ into the next inertia term. The range check occurs before this division. A single near-zero entry can therefore invalidate an entire model even when the other entries and their block sums are well behaved.

## Controlled simulation

Independent one-move trials, 3,000 independent particles per row, CPU NumPy, PCG64 seeds 20261130 through 20261142 in table order. Each draws a fresh normalized-uniform z unless labeled flat. “Kick” draws independent speeds directly. “Inertia” sets p=g=z and retains .9v. “Social” sets p=z and draws an independent target g per trial. “Both” draws independent personal and global targets. “Flat” starts every block at its centroid with an independent social target. All social/cognitive trials use c₁=c₂=1.4. These controlled targets isolate displacement, without fitness selection or a shared population-wide leader. Flat is a geometry control only.

| M,m | a | Move | Empirical reset % [95% Wilson] | Conditional formula % averaged over states | Redrawn speeds % | Poisson % |
|---|---:|---|---|---:|---:|---:|
| 20,128 | 1e−5 | Kick | 32.77 [31.11,34.47] | 32.71 | 0 | 33.43 |
| 169,128 | 1e−5 | Kick | 96.77 [96.07,97.34] | 96.82 | 0 | 96.89 |
| 60,42 | 1e−5 | Kick | 12.30 [11.17,13.52] | 12.33 | 0 | 12.50 |
| 20,64 | 1e−5 | Kick | 9.67 [8.66,10.78] | 9.67 | 0 | 9.63 |
| 20,128 | 5e−6 | Kick | 18.67 [17.31,20.10] | 18.32 | 0 | 18.41 |
| 20,128 | 2e−5 | Kick | 55.17 [53.38,56.94] | 54.85 | 0 | 55.68 |
| 20,128 | 1e−5 | Inertia | 29.53 [27.93,31.19] | 30.03 | 0 | 30.66 |
| 20,128 | 1e−5 | Social | 33.47 [31.80,35.18] | 34.08 | 99.41 | — |
| 169,128 | 1e−5 | Social | 97.13 [96.47,97.67] | 96.88 | 99.37 | — |
| 20,128 | 1e−5 | Both | 34.97 [33.28,36.69] | 33.74 | 99.88 | — |
| 20,128 | 1e−5 | Flat | 0 [0,.13] | 0 | 99.33 | — |
| 20,128 | 1e−4 | Social | 98.47 [97.96,98.85] | 98.18 | 95.08 | — |
| 20,64 | 1e−5 | Social | 10.07 [9.04,11.19] | 9.62 | 99.66 | — |

The identical ambient dimension 2,580 gives different risks for (20,128) and (60,42). Wider blocks expose more tiny coordinates. Flat blocks allow zero resets with over 99% of velocities redrawn because every coordinate remains farther than a from either wall. Increasing a tenfold in the 20-class social case reduces velocity repairs and raises whole-particle failures. Uncertainty intervals apply to independent simulated trials. The archived moves share histories, so treating all 3,750 as independent binomial replicates would give misleading intervals for real-data rates.

**Classification.** The archived boundary mechanics are verified correct under the declared §3.4.2 policy. The scaling with block width and regeneration of useful coordinates are methodological limitations. Sensitivity to vmax, initialization law and displacement is measurable. The response of multi-generation search fitness to new budgets requires further verification on training-side data.
