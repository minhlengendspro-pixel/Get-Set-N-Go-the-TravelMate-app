param(
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$DistDir = Join-Path $ProjectRoot "dist"
$ArchiveName = "TravelMate-AI-v$Version.zip"
$ArchivePath = Join-Path $DistDir $ArchiveName
$StagingRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("travelmate_release_" + [Guid]::NewGuid().ToString("N"))
$StagingDir = Join-Path $StagingRoot "TravelMate-AI-v$Version"

$ExcludedDirNames = @(
    ".git",
    ".vscode",
    "dist",
    ".venv",
    "venv",
    "__pycache__",
    "vietnam_tourism"
)

$ExcludedRelPaths = @(
    "TravelMate_Chat_History.html"
)

$ExcludedFileNames = @(
    ".env"
)

$ExcludedExtensions = @(
    ".pyc",
    ".pyo",
    ".log",
    ".zip"
)

New-Item -ItemType Directory -Path $DistDir -Force | Out-Null
New-Item -ItemType Directory -Path $StagingDir -Force | Out-Null

try {
    $allFiles = Get-ChildItem -Path $ProjectRoot -Recurse -File -Force
    $copiedCount = 0

    foreach ($file in $allFiles) {
        $relPath = $file.FullName.Substring($ProjectRoot.Length).TrimStart('\', '/')
        $relNorm = $relPath.Replace('\', '/')
        $segments = $relNorm.Split('/')

        # Loai tru thu muc khong dong goi
        $skipDir = $false
        for ($i = 0; $i -lt ($segments.Length - 1); $i++) {
            if ($ExcludedDirNames -contains $segments[$i]) {
                $skipDir = $true
                break
            }
        }
        if ($skipDir) { continue }

        # Loai tru duong dan cu the
        if ($ExcludedRelPaths -contains $relNorm) { continue }

        # Giu .env.example nhung loai bo .env va *.env
        $fileName = $file.Name
        $ext = $file.Extension.ToLowerInvariant()
        if ($fileName -ne ".env.example") {
            if (($ExcludedFileNames -contains $fileName) -or ($ext -eq ".env")) {
                continue
            }
        }

        if ($ExcludedExtensions -contains $ext) { continue }

        # Loai tru du lieu tho / tai lieu trong backend/data/ (*.xlsx, *.pdf, *.html)
        if ($relNorm -like "backend/data/*" -and ($ext -in @(".xlsx", ".pdf", ".html"))) {
            continue
        }

        $destFile = Join-Path $StagingDir $relPath
        $destParent = Split-Path -Parent $destFile
        if (-not (Test-Path $destParent)) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }
        Copy-Item -Path $file.FullName -Destination $destFile -Force
        $copiedCount++
    }

    if (Test-Path $ArchivePath) {
        Remove-Item $ArchivePath -Force
    }

    $ProgressPreference = "SilentlyContinue"
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $StagingRoot,
        $ArchivePath,
        [System.IO.Compression.CompressionLevel]::Optimal,
        $false
    )
    $sizeMb = [math]::Round((Get-Item $ArchivePath).Length / 1MB, 2)

    Write-Host "=====================================================" -ForegroundColor Green
    Write-Host " Da dong goi thanh cong: $ArchivePath" -ForegroundColor Green
    Write-Host " So tep da dong goi   : $copiedCount" -ForegroundColor Green
    Write-Host " Dung luong file zip  : $sizeMb MB" -ForegroundColor Green
    Write-Host "=====================================================" -ForegroundColor Green
    Write-Host "Kiem tra an toan:" -ForegroundColor Cyan
    Write-Host " - Da loai tru: .git, .venv, __pycache__, .env/*.env, dist, vietnam_tourism, TravelMate_Chat_History.html, *.xlsx/*.pdf/*.html trong backend/data"
    Write-Host " - Da giu lai : .env.example, Dockerfile.*, docker-compose.yml, setup.ps1, run_travelmate.bat, places_enriched.json, frontend/assets/places/*"
}
finally {
    if (Test-Path $StagingRoot) {
        Remove-Item -Path $StagingRoot -Recurse -Force -ErrorAction SilentlyContinue
    }
}
