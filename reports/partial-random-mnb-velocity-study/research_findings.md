# What survived the velocity change?

The study covers all 84 scheduled cells. Each dataset contributes six matched cases per setting, using two overlapping units and three roots. Differences are left minus right in percentage points (pp). Confidence is high in the arithmetic for this panel and limited for transfer to other data. There are no inferential tests. Read each pair of numbers in **20News, LSU Family** order.

Use [summary](summary.csv) for population means and SD, [pair records](paired_comparisons.csv) for individual contrasts and the [workbook](AFS-RGMNB_部分參數隨機生成與PSO速度限制實驗報告.xlsx) for figures. IDs such as 20news-101-42-V06 join all tables. In the references below Vxx means all records ending in that code grouped by dataset. Diagnostics pool 18 swarms per setting per dataset as accounting units only.

## RQ1. Did wider symmetric bounds reduce redraw?

Yes throughout V00–V05. The percentages were 97.517, 94.781, 81.261, 26.997, 1.275, 0.003 on documents and 97.467, 94.725, 79.019, 21.119, 0.296, 0 on LSU. V00 severely limits retention of the proposed velocity under this repair rule. That finding alone does not establish that it is too restrictive for prediction. [Counters](velocity_diagnostics.csv), redraws / coords, sheet 06.

## RQ2. Did the same change promote regeneration?

Yes, saturating at 100%. The six rates were 2.22, 26.00, 97.64, 100, 100, 100% and 5.22, 45.44, 99.76, 100, 100, 100%. Each rate uses 4,500 proposals. One invalid coordinate invalidates the entire proposal under Q07. V06 broke that pattern with only 24 and 4 resets across 4,500 attempts per dataset. See sheet 06 and resets / moves in the same records. This pattern depends on the position test.

## RQ3. Did the transferred interval improve on V00?

Mean accuracy increased in both datasets. V06 scored 40.756% and 61.939% versus 40.058% and 61.528%. Paired gains were +0.698 and +0.411 pp, with wins/ties/losses 5/0/1 and 4/1/1. Against the initial best the gains were +0.698 and +0.380 pp. These are descriptive improvements on development data. Sheet 05, V06 with reference V00 or initial.

## RQ4. Did positivity help relative to V05?

The sign reversed across datasets. V05 scored 39.271% and 62.429%. V06 minus V05 was +1.484 pp (5/0/1) and −0.490 pp (1/1/4). On LSU, the strongest PSO-labelled mean arose with no accepted movement. All V05 winners were initial or regenerated. The transfer changes the distribution of initial velocities as well as subsequent repairs. Sheet 05, V06 with reference V05 and [provenance](winner_provenance.csv).

## RQ5. Did PSO consistently beat equal-budget search?

No setting won all twelve comparisons. V06 gained 0.825 pp on documents (6/0/0) but lost 0.032 pp on LSU (2/0/4). V01 was positive on both means (+0.438, +0.237 pp, 5/1/0 and 5/0/1). V02–V04 also had positive means in both, with mixed case outcomes. V05 lost 0.659 pp on documents and gained 0.459 on LSU. A fresh-draw stream can win a small panel by chance. Sheet 05, random columns in summary and reference random.

## RQ6. Did search gains carry through to validation?

Only sometimes. V06 minus V00 raised **ensemble** Dsearch accuracy by 0.442 and 0.296 pp. Of five and four positive search differences, four and three also improved validation. Relative to random search V06 changed Dsearch by +0.116 and −0.197 pp. Individual swarm fitness is distinct. Its mean initial to final change for V06 was 39.561% to 40.265% and 73.599% to 73.975%. Strict retention guarantees nondecreasing swarm best scores only. Dsearch reuse makes these in-sample scores optimistic candidates for comparison. Sheet 08, search_pp and accuracy_pp in V06 pairs, best_initial and fitness in provenance.

## RQ7. Did accepted motion contribute?

There is direct evidence that accepted moves produced search winners in V06. There is insufficient evidence to attribute the gains specifically to cognitive and social guidance. Across 18 swarms per dataset, V06 origins (initial, reset, accepted with redraw, accepted without redraw) were (1,0,0,17) and (6,0,3,9). Accepted candidates strictly beat the best initial or regenerated candidate in 17 and 12 swarms versus 2 and 1 for V00. V06 yielded 2,529 and 1,300 strict accepted personal improvements and 46 and 18 strict global improvements. V05 yielded none.

Mean raw-to-repaired cosine approached one (0.99966 and 0.99976) for V06 but raw-to-normalized displacement averaged 0.00103 and −0.12873 on accepted moves. A large positive common component can shrink probabilities and change directions under normalization. Alternative explanations include inertia or convergence towards diffuse rows. No component ablation was run. Sheet 06, [block sums](directional_search_diagnostics.csv) filtered to all and [origin records](winner_provenance.csv). Undefined displacement alignment for V03–V05 is missing.

## RQ8. Did any mean beat the prior-only diagnostic?

No. Its 42.67% and 62.52% remained above even the largest observed PSO means by 1.911 and 0.095 pp respectively. No document case beat prior-only. The LSU V05 comparison split 3/0/3. The diagnostic estimates **all** conditional rows on Dsearch and uses a different stream for its 300 prior draws per swarm. This motivates testing the information source and class selection separately. See sheets 01 and 04, reference prior_only and the [audit](../partial-random-mnb/independent_audit.md).

## RQ9. Did costs change?

Mean inclusive PSO time ranged from 0.308 to 0.340 s and 1.190 to 1.240 s. Corresponding mean build ranges were 2.665–2.740 and 5.418–5.456 s. V06 minus V00 averaged −0.014 and −0.049 s in PSO, +0.043 and −0.027 s in construction. Against V05 the V06 build differences were +0.075 and +0.010 s. The two V06 smoke jobs had separate feature timers. Fixed order, worker warm-up, host load and feature reuse weaken any claim about speed. Peak process working set through case scoring reached 456.62 MiB. That is a running high-water mark. See sheet 07 and [timers](runtime_memory_comparison.csv).

The clearest result is that velocity retention, accepted displacement and validation gains are different phenomena. Keep the five-update budget pending a controlled attribution experiment. No setting has been selected for the thesis.
