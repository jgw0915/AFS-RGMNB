# Capacity and duration planning

Frozen default design with fit diagnostics and independent BAG. The [case ledger](experimental_schedule.csv) describes full cases. The screening column flags the subset. The following totals assume one worker, no cache reuse and no early stops. Counts cover both datasets. Memory is the largest modeled worker. Disk is a planning allowance for the stage. Estimates are separate from the measured [desktop engineering log](smoke/engineering.csv).

|Stage|Levels|Screen|Full|Max MiB|Disk MiB|Adaptive fits|P05 calls|Distinct budget¹|Search calls²|Desktop minutes|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|S0|1|4|12|1197|144|576|0|0|0|1.5|
|S1|4|16|48|1348|576|2304|43200|122400|122400|19.5|
|S2|4|16|48|1260|612|16896|316800|897600|897600|38.1|
|S3|4|16|48|1197|576|12816|43200|122400|122400|21.2|
|S4|4|16|48|1197|576|12816|43200|122400|122400|21.2|
|S5|1|4|12|1197|144|576|10800|39600|41400|2.0|
|S6|3|12|36|1202|432|1728|75600|214200|214200|7.0|
|S7|5|20|60|1197|720|2880|351000|1044000|1044000|18.9|
|S8|5|20|60|1378|732|9792|308400|886800|886800|65.4|

¹ Maximum budget after sharing identical initialization, not an empirical deduplication of probability vectors. For G groups, p particles, i updates, P05 uses Gp(1+i), P04 adds Gpi and P02 adds Gp(1+i). P03 adds none. P06 adds Gpi distinct update opportunities in S5. ² S5 physically recalculates the initial Gp for P06. B fitting and label predictions are outside randomized fitness calls. Adaptive fits ≤ GLTmax. Screening at identical factors costs about one third before caching.

## Calibration

[Estimator](../../tools/plan_phase_c_resources.py) uses measured S0 wall seconds of 4.67 and 10.24 and S5 seconds of 6.07 and 14.29 in dataset order 20News, LSU. For S1–S8, decompose each S5 wall time. Multiply sampling, candidate fitting and scoring by (m/128)(G/3)(L/4)(Tmax/4). Scale the four matched Bagging builds by G/3. Multiply inclusive P05, extra P04 search and P02 random time by (m/128)(G/3)(Np/50)((Imax+1)/6). Retain P06 only in S5. Hold remaining costs fixed. This yields about 3.25 serial desktop hours in total. Actual costs can differ substantially because of sparsity, early stopping, shared tasks, I/O, host load, memory pressure and non-linear scaling. These are extrapolations from one unit per dataset. Recalibrate using the server smoke before booking time.

## Admission

[design.estimate](../../scripts/progressive/design.py) calls Phase B estimate_bytes with 3,100 search rows, 26/82 MiB source allowances and 10 population buffers, fixed scores, full decoded matrices, histories and controls. Add three dense M × 60,000 working arrays, 128 MiB headroom and selected matrix/receipt allowances. Sparse observations remain sparse. Disk per case includes 12 MiB base plus feature/member and round history terms. Log size can grow on repeated failures. The default total modeled allocation is 3072 MiB with 1024 MiB free RAM and 1024 MiB disk reserves. Preflight checks 1180 MiB per worker, then the actual panel estimate applies. Preflight alone cannot guarantee stage admission.

[scheduler.capacity](../../scripts/progressive/scheduler.py) checks all pending storage and max worker cost times workers before scheduling, then rechecks free resources per running worker at supported boundaries. The live check deliberately requires additional free space even when allocations are resident. No OS cap, process eviction, spill or protection against concurrent external allocations. Peak RSS is process lifetime, CPU samples vary with event spacing. The optional deadline applies per invocation, cooperatively. Keep output local and shared work within a single scheduler.
