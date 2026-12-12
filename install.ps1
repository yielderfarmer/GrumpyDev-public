# PowerShell entry point for the cross-platform Paco installer.
$scriptPath = Join-Path $PSScriptRoot 'paco_cli.py'
foreach ($name in 'python', 'python3', 'py') {
    $candidate = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue
    if (-not $candidate -or $candidate.Source -match '[\\/]WindowsApps[\\/]') { continue }
    $launcherArgs = if ($name -eq 'py') { @('-3') } else { @() }
    $probe = & $candidate.Source @launcherArgs -c "import sys; print('paco-python' if sys.version_info >= (3, 11) else '')" 2>$null
    if ($LASTEXITCODE -eq 0 -and $probe -ceq 'paco-python') {
        & $candidate.Source @launcherArgs -X utf8 $scriptPath install @args
        exit $LASTEXITCODE
    }
}
Write-Error 'Paco requires Python 3.11 or later.'
exit 1
