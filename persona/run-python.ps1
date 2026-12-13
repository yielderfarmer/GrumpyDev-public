param([string]$scriptPath)

foreach ($name in 'python.exe', 'python3.exe', 'py.exe') {
    $launcherArgs = @()
    if ($name -eq 'py.exe') { $launcherArgs = @('-3') }
    foreach ($candidate in (Get-Command $name -All -CommandType Application -ErrorAction SilentlyContinue)) {
        if ($candidate.Source -match '[\\/]WindowsApps[\\/]') { continue }
        $version = & $candidate.Source @launcherArgs --version 2>$null
        if ($LASTEXITCODE -eq 0 -and $version -match '^Python (\d+)\.(\d+)' -and
            [version]::new([int]$Matches[1], [int]$Matches[2]) -ge [version]'3.11') {
            & $candidate.Source @launcherArgs -X utf8 $scriptPath @args
            exit $LASTEXITCODE
        }
    }
}
Write-Error 'Paco requires Python 3.11 or later.'
exit 1
