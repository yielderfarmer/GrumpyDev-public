# PowerShell entry point for the cross-platform Paco installer.
$scriptPath = Join-Path $PSScriptRoot 'paco_cli.py'
foreach ($name in 'python.exe', 'python3.exe', 'py.exe') {
    $candidate = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue
    if (-not $candidate -or $candidate.Source -match '[\\/]WindowsApps[\\/]') { continue }
    $launcherArgs = @()
    if ($name -eq 'py.exe') { $launcherArgs = @('-3') }
    $version = & $candidate.Source @launcherArgs --version 2>$null
    if ($LASTEXITCODE -eq 0 -and $version -match '^Python (\d+)\.(\d+)' -and
        [version]::new([int]$Matches[1], [int]$Matches[2]) -ge [version]'3.11') {
        & $candidate.Source @launcherArgs -X utf8 $scriptPath install @args
        exit $LASTEXITCODE
    }
}
Write-Error 'Paco requires Python 3.11 or later.'
exit 1
