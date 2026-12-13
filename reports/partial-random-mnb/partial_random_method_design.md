# What changes for each ensemble member

The [specification](../../docs/methodology/partial_random_mnb_specification.md) defines the professor-directed revision. The December manuscript remains the Total specification. The feature stage is identical. The two methods differ only after the last G subsets are known.

| Aspect | Total | Partial |
|---|---|---|
| Priors | All M random | All M random |
| Conditional rows | M random | Two random, M−2 estimated on Dsearch |
| Position, velocity, personal and global memories | M(1+m) | M+2m |
| Independent simplex dimensions | M−1+M(m−1) | M−1+2(m−1) |
| Q07 reset | Priors, all rows and velocity | Priors, two rows and reduced velocity |
| Returned model | Full multinomial probabilities | Full multinomial probabilities |

At m=128, the 20-class particle goes from 2,580 to 276 coordinates (89.30% fewer). The 169-class particle goes from 21,801 to 425 (98.05% fewer). This does not predict proportional speed or memory changes. Each fixed class still competes for every sample and its prior remains dynamic.

The private LetterRecognition reference chooses one pair per model and uses that layout for initialization, movement, decoding, scoring and validation. We use its idea of caching the conditional part and refreshing priors. Our score is a count-weighted log sum on an ordered subset. Categorical tables, bootstrap bags, Dirichlet draws, clipped moves and training-fold fitness do not carry over. Uniform selection of a pair per swarm is provisional. The pair is sorted by index in the declared class sequence. A model with fewer than three classes is rejected.

A fitted Dsearch ensemble estimates every prior and row on Dsearch. A second diagnostic fits all rows there but samples priors independently. Both help isolate the information available from fitted counts. The PSO versus independent comparison holds that information fixed within each method. An advantage over Total alone cannot identify a directional optimization effect.
