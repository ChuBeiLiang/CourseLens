# STEP 13：使用独立Python >=3.10环境，不自动安装或覆盖.env。
param([string]$PythonPath = $env:COURSELENS_PYTHON, [switch]$Check)
$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
if (-not $PythonPath) {
    $PythonPath = Join-Path $env:USERPROFILE '.conda\envs\courselens310\python.exe'
}
if (-not (Test-Path -LiteralPath $PythonPath -PathType Leaf)) {
    throw 'Python not found. Set COURSELENS_PYTHON or pass -PythonPath with a Python >=3.10 interpreter.'
}
& $PythonPath -B (Join-Path $projectRoot 'backend\check_runtime.py')
if ($LASTEXITCODE -ne 0) { throw 'Runtime check failed. See the dependency installation command above.' }
if ($Check) { return }
Set-Location -LiteralPath (Join-Path $projectRoot 'backend')
Write-Host 'CourseLens FastAPI: http://127.0.0.1:8765  Docs: http://127.0.0.1:8765/docs'
& $PythonPath -m uvicorn app:app --host 127.0.0.1 --port 8765 --workers 1
if ($LASTEXITCODE -ne 0) { throw 'Backend stopped with an error.' }
