
# PowerShell entry point for the cross-platform Paco installer.
$scriptPath = Join-Path $PSScriptRoot 'paco_cli.py'
foreach ($name in 'py', 'python', 'python3') {
    $candidate = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue
    if (-not $candidate -or $candidate.Source -match '[\\/]WindowsApps[\\/]') { continue }
    $launcherArgs = if ($name -eq 'py') { @('-3') } else { @() }
    & $candidate.Source @launcherArgs -c "import sys; sys.exit(sys.version_info < (3, 11))" 2>$null
    if ($LASTEXITCODE -eq 0) {
        & $candidate.Source @launcherArgs $scriptPath install @args
        exit $LASTEXITCODE
    }
}
Write-Error 'Paco requires Python 3.11 or later.'
exit 1
