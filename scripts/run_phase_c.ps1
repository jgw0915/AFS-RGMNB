param(
    [string]$Python = 'python',
    [ValidateRange(0.01,30)][double]$Minutes = 30,
    [string]$DataRoot = '.'
)
$ErrorActionPreference = 'Stop'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$clock = [Diagnostics.Stopwatch]::StartNew()
$root = 'reports/phase-c-controlled-scale-up'
foreach ($phase in @('replication','controlled_pilot')) {
    $file = Join-Path $root ($phase + '_schedule.csv')
    $rows = @(Import-Csv -LiteralPath $file | Where-Object { $_.scope -ne 'reuse replication' })
    foreach ($dataset in @('lsu','20news')) {
        $remaining = $Minutes - $clock.Elapsed.TotalMinutes
        if ($remaining -le 0) { exit 2 }
        $budget = $remaining.ToString('G',[Globalization.CultureInfo]::InvariantCulture)
        $call = @('scripts/run_phase_b.py','execute','--dataset',$dataset,'--phase-c-pools',
                  '--data-root',$DataRoot,'--schedule',$file,'--workers','1','--memory-mib','3072',
                  '--minutes',$budget,'--output',('outputs/phase-c-' + $phase),'--select')
        $call += @($rows | Select-Object -ExpandProperty id)
        & $Python @call
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    }
}
