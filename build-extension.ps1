# Build the React/TypeScript extension; backend runtime configuration is in start-backend.ps1.
param([switch]$SkipInstall)
$ErrorActionPreference = 'Stop'
$extensionRoot = Join-Path $PSScriptRoot 'extension'
Set-Location -LiteralPath $extensionRoot
$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if ($npmCommand) {
    $runner = $npmCommand.Source
    $runnerArgs = @()
} else {
    # Fallback to the existing tool Node and workspace-local npm.
    $runner = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe'
    $npmCli = Join-Path $PSScriptRoot '.build-tmp\npm-tool\package\bin\npm-cli.js'
    if (-not (Test-Path -LiteralPath $runner) -or -not (Test-Path -LiteralPath $npmCli)) {
        throw 'Node/npm not found. Install Node.js LTS, restart the terminal and retry.'
    }
    $env:PATH = (Split-Path -Parent $runner) + ';' + $env:PATH
    $runnerArgs = @($npmCli)
}
if (-not $SkipInstall) {
    & $runner @runnerArgs ci --cache (Join-Path $PSScriptRoot '.build-tmp\npm-cache') --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed.' }
}
& $runner @runnerArgs run build
if ($LASTEXITCODE -ne 0) { throw 'React build failed.' }
