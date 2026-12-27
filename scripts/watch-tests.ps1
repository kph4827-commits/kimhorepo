param([int]$IntervalSeconds = 60)
$ErrorActionPreference = 'Stop'
if ($IntervalSeconds -lt 10) { throw 'Minimum interval is 10 seconds' }
Set-Location (Join-Path $PSScriptRoot '..')
$last = ''
while ($true) {
    try {
        $dirty = git status --porcelain
        if ($LASTEXITCODE -ne 0) { throw 'Git status failed' }
        if (-not $dirty) {
            git pull --ff-only
            if ($LASTEXITCODE -ne 0) { throw 'Sync failed; no overwrite attempted' }
        }
        $head = git rev-parse HEAD
        if ($LASTEXITCODE -ne 0) { throw 'Cannot read HEAD' }
        if ($head -ne $last -or $dirty) {
            python -m unittest discover -s tests -v
            if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed' }
            $last = $head
        }
    } catch {
        Write-Warning $_
    }
    Start-Sleep -Seconds $IntervalSeconds
}
