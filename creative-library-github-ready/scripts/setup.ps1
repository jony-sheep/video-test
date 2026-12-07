param(
    [switch]$Full
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $ProjectRoot ".venv"
$Python = Join-Path $VenvPath "Scripts\python.exe"

if (-not (Test-Path -LiteralPath $Python)) {
    python -m venv --system-site-packages $VenvPath
}

& $Python -m pip install --upgrade pip
& $Python -m pip install -e "$ProjectRoot\app[dev]"

if ($Full) {
    & $Python -m pip install -e "$ProjectRoot\app[asr,ocr,server,db,retrieval]"
}

Write-Host "Bootstrap complete."
Write-Host "Run: .\scripts\run.ps1 doctor"
