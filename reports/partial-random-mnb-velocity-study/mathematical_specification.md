# Probability and motion specification

The December 11 manuscript describes [Total](../partial-random-mnb/total_random_version_verification.md). The [Partial revision](../../docs/methodology/partial_random_mnb_specification.md) and interval study follow it chronologically. Equations (3.1)–(3.13) finish first. Use Dfit vocabulary, supervised scoring and fitted candidates, Dsearch candidate accuracy and the G final subspaces. Do not restart feature selection in the optimizer.

## (3.14)–(3.16) and the decoded model

For each ordered subspace S of size m, choose two distinct class indices uniformly without replacement once per swarm, and sort by the Dfit class order. For every other class y let N(y,j) be the sum of Dsearch feature counts for that class. Within S set

    θ(y,j) = [N(y,j)+α] / [Σ(k in S) N(y,k) + mα].

Summing the m numerators gives the denominator. Positive α and m > 1 keep each entry strictly between zero and one. The two searched rows and all priors π are independent open-uniform draws divided by their own block sums. A reset redraws exactly these blocks. No fitted starting candidate or empirical prior is substituted.

| Layout | Coordinates | Free after block constraints | 20News stored / free | LSU stored / free |
|---|---:|---:|---:|---:|
| Total | M(1+m) | M(1+m)−M−1 | 2,580 / 2,559 | 21,801 / 21,631 |
| Partial | M+2m | M+2m−3 | 276 / 273 | 425 / 422 |

The stored-coordinate reductions are 89.30% and 98.05%. Decoding restores M rows of length m. All classes compete using log π(y) + Σ(j in S) x(j) log θ(y,j). Cache only the sum for fixed classes. Every π remains dynamic. Maximize Dsearch accuracy and retain first-index ties. This fitness reuses estimation data.

## (3.17)–(3.19) on reduced coordinates

Take scalar r₁ and r₂ per particle and the previous personal and global histories p and g. Compute all proposed velocities before scoring any updated particle.

    u = 0.9 v + 1.4 r₁(p − z) + 1.4 r₂(g − z)
    v′(j) = u(j) if finite and ℓ ≤ u(j) ≤ h, otherwise a fresh Uniform(ℓ,h)
    q = z + v′
    z′(B) = q(B) / Σ(j in B) q(j)   for B = priors, row 1, row 2

Initial and regenerated velocities also use Uniform(ℓ,h). The numerical sampler ordinarily excludes the high endpoint. The validity check accepts equality at both velocity limits. Under Q07, any nonfinite q or coordinate outside the **open** unit interval invalidates the whole proposal before normalization. Draw a fresh z and v, keeping layout and histories. No clipping or reflection. Strict personal gains replace history, including those from regenerated candidates. The first maximal personal score determines the group winner. Stop at exact position equality or the cap. Equation (3.20) is equal voting across G historical winners with first-class-order ties.

For a valid block with positive velocity sum s, the displacement is (v′(j) − z(j)s)/(1+s). Thus (0.8,0.2) plus (0.01,0.09) becomes (0.81/1.10,0.29/1.10). The first probability drops to 0.73636 despite positive raw movement. This identity explains why repair cosine cannot establish directional displacement.

## Diagnostics

For each block and the whole vector, compare u with the repaired velocity **before** possible regeneration and separately with z′−z **only for accepted proposals**. Average per-vector cosine sums over their defined counts. Undefined vectors are counted separately. Divide velocity norm sums by attempts and L1/L2 displacement sums by accepts. A missing denominator yields no estimate. Compare the largest accepted fitness with the best among all initial and regenerated draws within the same swarm. A strict win addresses fresh draws in that swarm only. The independent-search ensemble is a separate comparison.
