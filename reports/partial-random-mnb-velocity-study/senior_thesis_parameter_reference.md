# Origin of the positive-only interval

何政賢（2024）。《以粒子群最佳化方法優化應用於二類別資料之隨機集成演算法》。國立成功大學碩士論文。*Random Ensemble Algorithms with Particle Swarm Optimization for Bi-class Data*. [NCKU catalogue](https://nckur.lib.ncku.edu.tw/handle/987654321/315615).

The local reference inspected during the study had SHA-256 `5779692ceb97bd7ac79aa70ae1508ffdb170bcac3e8840d63ad4331ea921b430`. Consult equation (2.11), §5.2 and Table 5.2 (printed page 36, PDF page 47). The PDF and laboratory programs are excluded from the repository. The senior's actual implementation has not been verified.

| Quantity | PSO-TRENB table | V00 | V06 |
|---|---|---|---|
| Velocity | [10⁻¹⁰, 1] | [−10⁻⁵, 10⁻⁵] | [10⁻¹⁰, 1] |
| Position | [10⁻¹⁰, 1] | strict (0,1) before normalization | unchanged |
| Particles | 50 | 50 | 50 |
| Inertia | 0.9 | 0.9 | 0.9 |
| Cognitive and social | 2 each | 1.4 each | 1.4 each |
| Maximum updates | 100 | 5 | 5 |
| Model | binary ensemble | multiclass Partial MNB | same as V00 |

Only the velocity interval was transferred. The existing coordinate redraw, Q07 whole-particle regeneration and three probability-block normalizations determine what happens in this code. V05 is a separate symmetric comparison. The senior's table does not establish equivalence of repair, normalization, initialization, stopping or data roles.
