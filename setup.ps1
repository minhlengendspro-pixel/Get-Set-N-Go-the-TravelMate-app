param(
    [switch]$UpgradePip
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

Write-Host "=====================================================" -ForegroundColor Cyan
Write-Host "   TravelMate AI (Get-Set-N-Go) - Setup Local (Windows)" -ForegroundColor Cyan
Write-Host "=====================================================" -ForegroundColor Cyan

# 1. Kiem tra Python (>= 3.10, khuyen nghi 3.13)
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    Write-Error "Khong tim thay lenh 'python'. Vui long cai dat Python 3.10+ (khuyen nghi 3.13) va them vao PATH."
    exit 1
}

$pyVersionStr = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}')"
$pyOk = & python -c "import sys; print('OK' if sys.version_info >= (3, 10) else 'LOW')"
if ($pyOk.Trim() -ne "OK") {
    Write-Error "Phien ban Python hien tai ($pyVersionStr) qua cu. Vui long nang cap len Python 3.10+ (khuyen nghi 3.13)."
    exit 1
}
Write-Host "[1/4] Phat hien Python $pyVersionStr" -ForegroundColor Green

# 2. Tao va cai dat backend\.venv
$BackendVenv = Join-Path $ProjectRoot "backend\.venv"
$BackendPython = Join-Path $BackendVenv "Scripts\python.exe"
if (-not (Test-Path $BackendPython)) {
    Write-Host "[2/4] Dang tao moi truong ao backend\.venv..." -ForegroundColor Yellow
    & python -m venv $BackendVenv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "[2/4] Da co san backend\.venv." -ForegroundColor Green
}

if ($UpgradePip) {
    & $BackendPython -m pip install --upgrade pip
}
Write-Host "      Dang cai dat thu vien Backend..." -ForegroundColor Cyan
& $BackendPython -m pip install -r (Join-Path $ProjectRoot "backend\requirements.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 3. Tao va cai dat frontend\.venv
$FrontendVenv = Join-Path $ProjectRoot "frontend\.venv"
$FrontendPython = Join-Path $FrontendVenv "Scripts\python.exe"
if (-not (Test-Path $FrontendPython)) {
    Write-Host "[3/4] Dang tao moi truong ao frontend\.venv..." -ForegroundColor Yellow
    & python -m venv $FrontendVenv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} else {
    Write-Host "[3/4] Da co san frontend\.venv." -ForegroundColor Green
}

if ($UpgradePip) {
    & $FrontendPython -m pip install --upgrade pip
}
Write-Host "      Dang cai dat thu vien Frontend..." -ForegroundColor Cyan
& $FrontendPython -m pip install -r (Join-Path $ProjectRoot "frontend\requirements.txt")
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# 4. Khoi tao backend\.env neu chua co
$RootEnv = Join-Path $ProjectRoot ".env"
$BackendEnv = Join-Path $ProjectRoot "backend\.env"
$EnvExample = Join-Path $ProjectRoot ".env.example"

if (-not (Test-Path $BackendEnv)) {
    if (Test-Path $RootEnv) {
        Copy-Item $RootEnv $BackendEnv
        Write-Host "[4/4] Da sao chep .env goc sang backend\.env." -ForegroundColor Green
    } elseif (Test-Path $EnvExample) {
        Copy-Item $EnvExample $BackendEnv
        Write-Host "[4/4] Da tao backend\.env tu .env.example." -ForegroundColor Yellow
        Write-Host "      QUAN TRONG: Hay mo file 'backend\.env' va dien MONGO_URI MongoDB Atlas truoc khi chay run_travelmate.bat!" -ForegroundColor Yellow
    } else {
        Write-Warning "[4/4] Khong tim thay .env.example de khoi tao backend\.env."
    }
} else {
    Write-Host "[4/4] Da co san backend\.env." -ForegroundColor Green
}

Write-Host ""
Write-Host "Hoan tat cai dat! Hay dam bao MONGO_URI trong backend\.env da hop le, sau do chay: run_travelmate.bat" -ForegroundColor Cyan
