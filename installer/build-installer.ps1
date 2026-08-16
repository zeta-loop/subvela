param(
    [Parameter(Mandatory = $false)]
    [string]$AppVersion = "0.1.0",

    [Parameter(Mandatory = $false)]
    [string]$FeedbackEndpoint = $env:SUBVELA_FEEDBACK_ENDPOINT,

    [switch]$SkipPyInstaller
)

$ErrorActionPreference = "Stop"

if ([string]::IsNullOrWhiteSpace($FeedbackEndpoint)) {
    $FeedbackEndpoint = "https://formspree.io/f/mpqypgzw"
}

$repoRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $repoRoot ".venv\Scripts\python.exe"
$specPath = Join-Path $repoRoot "subvela.spec"
$distDir = Join-Path $repoRoot "dist\SubVela"
$issPath = Join-Path $PSScriptRoot "subvela.iss"

$isccCandidates = @(
    "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
    "C:\Program Files\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
)

$isccPath = $isccCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $isccPath) {
    throw "Inno Setup 6 was not found. Install it and rerun this script."
}

if (-not (Test-Path $pythonExe)) {
    throw "Project virtual environment not found at $pythonExe"
}

if (-not $SkipPyInstaller) {
    Remove-Item -LiteralPath (Join-Path $repoRoot "build") -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath (Join-Path $repoRoot "dist") -Recurse -Force -ErrorAction SilentlyContinue
    $previousBuildChannel = $env:SUBVELA_BUILD_CHANNEL
    $previousAppVersion = $env:SUBVELA_APP_VERSION
    $previousFeedbackEndpoint = $env:SUBVELA_FEEDBACK_ENDPOINT
    try {
        $env:SUBVELA_BUILD_CHANNEL = "official"
        $env:SUBVELA_APP_VERSION = $AppVersion
        $env:SUBVELA_FEEDBACK_ENDPOINT = $FeedbackEndpoint
        & $pythonExe -m PyInstaller --clean -y $specPath
        if ($LASTEXITCODE -ne 0) {
            throw "PyInstaller build failed."
        }
    }
    finally {
        $env:SUBVELA_BUILD_CHANNEL = $previousBuildChannel
        $env:SUBVELA_APP_VERSION = $previousAppVersion
        $env:SUBVELA_FEEDBACK_ENDPOINT = $previousFeedbackEndpoint
    }
}

if (-not (Test-Path $distDir)) {
    throw "Expected PyInstaller output folder not found: $distDir"
}

& $isccPath "/DAppVersion=$AppVersion" $issPath
if ($LASTEXITCODE -ne 0) {
    throw "Inno Setup compilation failed."
}

Write-Host "Installer created in dist\installer" -ForegroundColor Green
