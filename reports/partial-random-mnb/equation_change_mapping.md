# Thesis revision proposal · no manuscript edits

The December 11 manuscript at 059f00b defines Total Random MNB. The changes below would apply only after adoption. Keep the original text, mapping and artifacts as a separately reproducible comparison.

| Location | Status | Proposed change |
|---|---|---|
| Chapter 1 motivation and objectives | Revise scope | Separate reducing the subset size from reducing the number of random rows. Ask whether fitted information or PSO accounts for improvement. Avoid promising superior performance. |
| §3.1 and Figure 3.1 (PDF p.24) | New steps | Keep the sampling loop. After its exit, show a per-member pair draw and a Dsearch branch into fixed-row estimation. Feed fixed rows into scoring and final decoding, bypassing velocity and reset operations. Keep one G-member vote. |
| §3.2.2 | New role | Dfit supplies vocabulary, JMH and candidate estimates. Dsearch selects subsets, estimates fixed rows and evaluates fitness. Explain dependence. Dvalidation is an additional development role, outside the original two-role training description. Preserve Dtest isolation. |
| §3.3, (3.1)–(3.13) | Unchanged | JMH, exploration, sequential sampling, candidate MNB, selection, inclusion update and stopping. Do not replace Dfit with Dsearch in (3.7). |
| §3.4.1 | New definitions | For each S_b define an ordered uniform two-index sample A_b, its complement F_b and Dsearch class-feature totals restricted to S_b. Require M>2. State that each draw is fixed across particles and resets. |
| (3.14) | Constraints unchanged | Apply positivity and unit sums to the full decoded model, including estimated rows. Distinguish these constraints from the three searchable blocks. |
| (3.15) | Mathematical modification | Retain normalized U for all priors. Use normalized V only for y∈A_b. Add a second case for y∈F_b, (N_search[y,j]+α)/(Σ_{k∈S_b}N_search[y,k]+mα). |
| (3.16) | Mathematical modification | Replace the vector by (π, θ[a₁,:], θ[a₂,:]). State D=M+2m and D−3 free coordinates. Define the decoder that restores all rows in class order. |
| §3.4.2, fitness before (3.17) | New definition | Evaluate the decoded MNB on every Dsearch class. Describe fixed log contributions and dynamic priors. |
| (3.17), (3.18) | Same operations, new domain | pbest and gbest are reduced vectors within one layout. Never compare coordinates across swarms. Decode only with that member’s fixed background. |
| (3.19) and subsequent prose | Same algebra, new domain | Position, velocity and differences have M+2m entries. Specify additive trial, scalar draws, speed redraw and strict raw-domain Q07 interpretation if approved. Reset only searchable coordinates and velocity. Normalize only three blocks. |
| (3.20) | Unchanged | One fully decoded historical winner per subset, equal votes and declared order for ties. |
| Notation table | Extend | Add A_b, a₁, a₂, F_b, N_search, θ_fixed, D_partial, decoder and optional cached score C_fixed. Revise z, v, p and global-best dimensions. Preserve M for classes, G for members. |
| §3.5 and Chapter 4 planning | Future evaluation | Distinguish development diagnostics from the primary comparator. Freeze selection policy, split roles, tuning and evaluation protocol before confirmatory use. |

The advisor-directed elements are all random priors, two random conditional rows and fixed Dsearch estimates for remaining classes. Uniform pair sampling, the M>2 scope guard, tie conventions and the exact raw-domain rule still require review.
