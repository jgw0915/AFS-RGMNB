# Scale-up gate decision

Engineering readiness is **limited to admitted desktop pilots**. The Phase A scientific decision to defer the unrestricted grid still applies.

| Gate | Status | Evidence or action needed |
|---|---|---|
| A · Mathematical equivalence | Pass for reference sampling and prepared CPU fitness, in the tested stack | Ordered draws, parameters, predictions and trajectory summaries matched frozen archives. The race backend independently passes a distribution check and changes the seeded trajectory. |
| B · Memory safety | Pass for measured desktop envelope | Previous population arrays are collectable before another swarm starts. Measured peaks fit admitted settings. At the high LSU corner, a two-unit training plan with controls estimates 12.72 GiB for one worker. It exceeds the desktop execution limit and available RAM. |
| C · Recovery | Pass at documented boundaries | Interruption after a real training-side feature round and synthetic interruptions after features and swarms recovered. A running swarm resumes from its original seed. Fold and configuration receipts prevent duplicate aggregation. |
| D · Deployment | Desktop pass, laboratory pending | One/two-worker scheduler and standalone smoke checks passed on desktop. Identify server edition/build, CPU, RAM, free disk, native wheels and permissions. Confirm with its own smoke and boundary tests. |
| E · Scientific readiness | Pending | Review the validation design, biological grouping, PSO position boundaries, regeneration vs directional gains, and the purpose of any larger budget with the advisor. |
| F · Execution approval | Pending for scale-up | Select configuration IDs, dataset, mode and target machine, then approve a resource budget. The full grid remains an inventory. |

The retained reference run and memory improvements concern engineering. Phase A most strongly supported a bounded LSU replication with m=128, Np=50–100 and Imax=5–10. A validation gain at ten updates coincided with zero accepted-move winners, so that gain cannot establish directional PSO benefit. Any wider interaction study should be preregistered independently. Reprofiling feature selection, source preparation and control serialization is necessary before raising G or either iteration limit. [Phase A decision](../pso-effectiveness-phase-a/summary_zh-TW.md)

The benchmark launcher uses process-based measurements and a fixed safety envelope. The scheduler's memory limit is an admission policy, with free-memory checks at boundaries, rather than an operating-system hard process cap. A host with other concurrent jobs can invalidate its budget. The default remains one worker. The current checkpoint scheme appears practical for small and medium jobs. Fleet scheduling, compact binary model receipts and within-swarm checkpoints would require additional engineering before multi-day experiments.
