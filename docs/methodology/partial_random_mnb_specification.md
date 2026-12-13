# Partial Random MNB · proposed revision

The December 11 manuscript defines total_random. This professor-directed change restricts the random conditional rows to two classes and estimates the rest on Dsearch. Uniform pair selection, seed separation, ordered serialization and Q07 below are implementation conventions pending review.

## Subsets and classes

Leave (3.1)–(3.13) unchanged. Establish the vocabulary, JMH scores and fitted candidate parameters on Dfit, compare candidates on Dsearch, complete adaptive sampling and take only the final G ordered subsets S_b, each of size m ≥ 2. Let M be the number of classes in the declared order. Require M > 2 and every class in Dsearch. Fail otherwise. For each swarm draw two distinct indices uniformly without replacement on a dedicated generator derived from its own seed, then sort by declared index. The pair A_b remains constant for every particle, update, reset and matched independent draw. F_b is its complement. Pairs may coincide across swarms.

For y in F_b and j in S_b let N[y,j] be the sum of Dsearch occurrence counts for that class and feature. Estimate once per member

    θ_fixed[y,j] = (N[y,j]+α) / (Σ_{k∈S_b} N[y,k]+mα),  α>0.

Use the same smoothing as fitted candidates. A zero-count row is uniform. Neither Dvalidation nor Dtest enters construction. Dsearch now informs conditional estimation as well as subset selection and fitness. Its accuracy is in-sample.

## Search and decoding

Independently draw M open unit uniforms U and two length-m open uniform vectors V. Set π=U/ΣU and θ[y,:]=V[y,:]/ΣV[y,:] for y in A_b. Store z=(π,θ[a₁,:],θ[a₂,:]) in subset order. No empirical prior or fitted particle. All decoded probabilities are finite, strictly positive and normalized per block. Decoding inserts the two rows into the immutable fixed background, yielding all M priors and M×m conditionals.

Stored dimensions are D_total=M(1+m) and D_partial=M+2m. Reduction is 1−D_partial/D_total. Simplex degrees of freedom are M−1+M(m−1) and M−1+2(m−1), respectively. The fixed estimates remain model parameters outside the particle.

For each particle use v′=.9v+c₁ρ₁(p−z)+c₂ρ₂(g−z), with independent scalar draws per particle and synchronous previous-generation bests. Redraw invalid velocity coordinates uniformly within ±vmax. Under Q07, if any raw coordinate of z+v′ lies outside (0,1) or is nonfinite, regenerate the three blocks and their velocity. Otherwise renormalize those three blocks. Retain personal histories across resets, replace only on strict gains and take the first maximizing pbest. Stop at exact position equality or the update limit.

Fitness is Dsearch accuracy across all M labels. Score y by log π[y]+Σ_{j∈S_b}x[j]log θ[y,j]. Cache only the fixed sum for each sample and fixed class in prepared mode. Always refresh all priors, recompute both searched rows and maximize in declared order. Require agreement with full reference predictions. Keep one decoded historical winner per subset. Use G equal votes and break ties in declared order (3.20).

Persist pair, feature order, data and software identity, seeds, source and fixed-row fingerprint with each swarm. Independent random search reuses the scored initial population, then draws new z values in that same layout to match the actual evaluation count. Each method has its own initialization. This is a multinomial count model without bagging, Dirichlet initialization or clipping.
