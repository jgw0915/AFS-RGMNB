# Local consolidation · 14 December 2026

The checkout started on experiment/phase-c-controlled-scale-up at cdec9204beb23c9269d2717e2d271d42108c0d31. One worktree, no operation in progress, empty index diff, no stashes or prior tags. Fetch without pruning and ls-remote agreed with all six tracking branches. Only cdec920 was unpublished. There were no remote-only commits. Every local tip was its own merge base with the starting HEAD. The main merge base was b28d72b.

## Recovery before integration

The private sibling backup under the user's home directory, AFS-recovery-20261214, holds history.bundle (SHA-256 d462284f6988b9fb3d1b3a5b7cee0f3bb449950f9e0cf920d0cd351526af51f4), refs, status, index, staged.patch (empty), unstaged.patch, and byte-checked working copies under work/ with hashes.json. Bundle verify, every heads entry, a separate bare clone and full fsck passed. To recover in a fresh directory, clone the bundle, create a recovery branch from the desired archive tag, and overlay the 13 original modified/untracked files from work/ using status. The protocol can alternatively be recovered by applying unstaged.patch to the initial tip. Do not apply both. The original index had no staged edits. The bundle alone covers committed history only.

Backed up ignored Phase A and Phase C receipts and the inspection folder separately. Other ignored data, original archives, older runs and caches remain in place. old_outputs.json inventories pre-existing output sizes and modification times. This is same-disk recovery, not off-site redundancy.

## Integrated history

Each initial name below is also an annotated tag with prefix `archive/20261214/`. All seven non-main branches were retired with git branch -d after fast-forward. There were no conflicts, discarded branches or duplicate partial implementations.

| Initial name | Tip | Content and disposition |
|---|---|---|
| refactor/full-thesis-framework | e76d445 | extraction and protected storage |
| refactor/revised-chapter3-workflow-20261125 | b111a1d | revised order and evidence |
| experiment/revised-method-diagnostics | e9a1081 | historical diagnostics retained |
| experiment/dna-taxonomy-validation-20261130 | a860eb6 | taxonomy audit and four mathematical fixes |
| main | b28d72b | corrected ten-fold reproduction across two datasets |
| experiment/pso-effectiveness-phase-a | 7b084a6 | paired development diagnostics |
| refactor/phase-b-scalable-experiments | 0aedd94 | compact search, scheduler, admission and receipt checks |
| experiment/phase-c-controlled-scale-up | cdec920 | training allowlists, opt-in pools and schedules |

The sole unstaged protocol extension and nine of twelve untracked files (two schedules, release review, desktop lock, integrity test and four tools) form a649e651e7e5eb933c1bc49dd4ddf6156ad6e4f6, tagged archive/20261214/recovered-phase-c. Main advanced directly to it. The handoff, lab reference script and machine-specific server deployment note remain local at their original paths, protected by .git/info/exclude. Review disclosure before sharing them. The existing Phase C replication and pilot directories show unfinished research. Their results were neither certified nor extended. Planning utilities and deployment instructions remain historical, with separate host approval required.

The Phase C scheduler adds an explicit pool option and extra diagnostics. Its default training path retains units 101/102. No src changes or earlier report differences from Phase B. Dated baselines superseded for active development remain reachable. No remote changes.
