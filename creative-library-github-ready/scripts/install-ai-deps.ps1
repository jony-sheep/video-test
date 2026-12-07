param()

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$VenvPath = Join-Path $ProjectRoot ".venv"
$Python = Join-Path $VenvPath "Scripts\python.exe"
$LogDir = Join-Path $ProjectRoot "logs"
$LogPath = Join-Path $LogDir "install-ai-deps.log"
$IndexUrls = @(
    "https://pypi.tuna.tsinghua.edu.cn/simple",
    "https://mirrors.aliyun.com/pypi/simple",
    "https://mirrors.cloud.tencent.com/pypi/simple"
)

function Install-Packages {
    param([string[]]$Packages)

    foreach ($IndexUrl in $IndexUrls) {
        Write-Host ""
        Write-Host "Installing $($Packages -join ', ') from $IndexUrl"
        & $Python -m pip install @Packages `
            --index-url $IndexUrl `
            --prefer-binary `
            --timeout 120 `
            --retries 5
        if ($LASTEXITCODE -eq 0) {
            return
        }
        Write-Warning "Mirror failed: $IndexUrl; trying the next mirror."
    }

    throw "Unable to install packages: $($Packages -join ', ')"
}

function Test-Module {
    param([string]$Module)
    & $Python -c "import importlib.util, sys; sys.exit(0 if importlib.util.find_spec('$Module') else 1)"
    return $LASTEXITCODE -eq 0
}

New-Item -ItemType Directory -Force $LogDir | Out-Null
Start-Transcript -Path $LogPath -Append

try {
    if (-not (Test-Path -LiteralPath $Python)) {
        python -m venv --system-site-packages $VenvPath
    }

    Install-Packages @("pip", "setuptools", "wheel")

    if (-not (Test-Module "faster_whisper")) {
        Install-Packages @("faster-whisper")
    }

    # Retry this small package separately because it was the point where the
    # previous Tsinghua mirror connection dropped.
    if (-not (Test-Module "Crypto")) {
        Install-Packages @("pycryptodome")
    }

    if (-not (Test-Module "rapidocr_onnxruntime")) {
        Install-Packages @("rapidocr-onnxruntime")
    }

    try {
        if (-not (Test-Module "paddle")) {
            Install-Packages @("paddlepaddle")
        }

        if (-not (Test-Module "paddleocr")) {
            Install-Packages @("paddleocr")
        }
    }
    catch {
        Write-Warning "PaddleOCR setup failed; RapidOCR remains available as the OCR fallback."
    }

    & $Python -c "import faster_whisper, rapidocr_onnxruntime; print('Core AI dependencies installed successfully')"
    if ($LASTEXITCODE -ne 0) {
        throw "Package import check failed."
    }
    Write-Host ""
    Write-Host "Installation completed."
    Write-Host "Log: $LogPath"
}
finally {
    Stop-Transcript
}
