# PowerShell entry point for the cross-platform Paco installer.
$runner = Join-Path $PSScriptRoot 'persona/run-python.ps1'
& $runner (Join-Path $PSScriptRoot 'paco_cli.py') install @args
exit $LASTEXITCODE
