# Publication proposal · no approval requested or executed here

Run only after approval of the exact main revision, report contents and tags. Review git status, fetch without pruning, compare current origin tips against the table in [consolidation](repository_consolidation.md), and stop if a remote branch or tag changed. No shared data, private receipts, handoff, server notes or reference file should be published. Keep the local recovery folder private. Review any newly reachable material before publication.

```powershell
git status --short --branch
git fetch --no-prune origin
git ls-remote --heads --tags origin
git log --graph --oneline --decorate origin/main..main
git diff --stat origin/main..main
git merge-base --is-ancestor origin/main main
if ($LASTEXITCODE) { throw "Review divergent origin/main" }
$publish = @('refs/heads/main:refs/heads/main',
  'refs/tags/total-random-mnb-v1.0:refs/tags/total-random-mnb-v1.0',
  'refs/tags/partial-random-mnb-v1.0:refs/tags/partial-random-mnb-v1.0',
  'refs/tags/archive/20261214/*:refs/tags/archive/20261214/*')
git push --dry-run --atomic origin @publish
if ($LASTEXITCODE) { throw "Review dry run" }
git push --atomic origin @publish
if ($LASTEXITCODE) { throw "Publication failed" }
git ls-remote --heads --tags origin
```

Verify main and the peeled annotated tag targets against the local SHAs. Verify main remains the default branch, review branch protection and open work, and wait for CI. Only with separate retirement approval, perform the following steps in the same PowerShell session. Skip retirement if any branch changes, a new collaborator has work there, checks fail or a branch is still needed. The five names below were the only non-main heads observed. Do not issue an unguarded retry after a rejection.

```powershell
git fetch --no-prune origin
if ($LASTEXITCODE) { throw "Fetch failed" }
if ((git rev-parse origin/main) -ne (git rev-parse main)) { throw "Review main" }
$retire = @('experiment/dna-taxonomy-validation-20261130',
  'experiment/pso-effectiveness-phase-a',
  'experiment/revised-method-diagnostics',
  'refactor/full-thesis-framework',
  'refactor/phase-b-scalable-experiments')
foreach ($branch in $retire) {
  $tip = git rev-parse "refs/tags/archive/20261214/$branch^{commit}"
  if ($LASTEXITCODE) { throw "Missing archive" }
  $remote = git ls-remote --heads origin "refs/heads/$branch"
  if ($LASTEXITCODE -or -not $remote -or ($remote -split '\s+')[0] -ne $tip) { throw "Review $branch" }
  git merge-base --is-ancestor $tip origin/main
  if ($LASTEXITCODE) { throw "Unmerged $branch" }
}
git push --dry-run --atomic origin --delete @retire
if ($LASTEXITCODE) { throw "Review retirement dry run" }
git push --atomic origin --delete @retire
git ls-remote --heads origin
```

The remote check and deletion are separate network operations. Coordinate a quiet window and recheck before the final command to avoid a concurrent update. No forced update, remote merge, history rewrite or local archive deletion is proposed.
