<#
.SYNOPSIS
    Full release verification for polymer-sim-assistant on Windows.
.DESCRIPTION
    1. Clean all artifacts
    2. Run pytest and ruff
    3. Build sdist + wheel to temp directory
    4. Verify wheel contents
    5. Clean up again
    Exits 1 on any failure.
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$script:CleanScript = Join-Path $PSScriptRoot "clean_build_artifacts.ps1"

# --- Environment setup ---
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:RUFF_CACHE_DIR = Join-Path $env:TEMP "ruff-cache-polymer-sim"

function Invoke-CleanupWithRetry {
    param(
        [string]$Label,
        [int]$Attempts = 3
    )

    $errors = @()
    for ($attempt = 1; $attempt -le $Attempts; $attempt++) {
        try {
            & $script:CleanScript
            return
        }
        catch {
            $errors += $_.Exception.Message
            if ($attempt -lt $Attempts) {
                $delaySeconds = 5 * $attempt
                Write-Warning "$Label failed on attempt $attempt/$Attempts. Retrying in $delaySeconds seconds..."
                Start-Sleep -Seconds $delaySeconds
            }
        }
    }

    Write-Error "$Label failed after $Attempts attempts. Last error: $($errors[-1])"
    exit 1
}

Write-Host "============================================"
Write-Host "  polymer-sim Release Verification"
Write-Host "============================================"
Write-Host "Project root: $ProjectRoot"
Write-Host ""

# --- Step 1: Clean ---
Write-Host "--- Step 1: Clean build artifacts ---"
Invoke-CleanupWithRetry -Label "Initial cleanup"
Write-Host ""

# --- Step 2: pytest ---
Write-Host "--- Step 2: Run pytest ---"
Push-Location $ProjectRoot
try {
    python -m pytest tests/ -v
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        Write-Error "pytest failed with exit code $exitCode"
        exit 1
    }
}
finally {
    Pop-Location
}
Write-Host ""

# --- Step 3: ruff ---
Write-Host "--- Step 3: Run ruff check ---"
Push-Location $ProjectRoot
try {
    python -m ruff check .
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        Write-Error "ruff check failed with exit code $exitCode"
        exit 1
    }
}
finally {
    Pop-Location
}
Write-Host ""

# --- Step 4: Build ---
Write-Host "--- Step 4: Build sdist + wheel ---"
$BuildOutputDir = Join-Path $env:TEMP "polymer-sim-build"
if (Test-Path $BuildOutputDir) {
    Remove-Item -Path $BuildOutputDir -Recurse -Force
}
New-Item -Path $BuildOutputDir -ItemType Directory -Force | Out-Null
$BuildLogFile = Join-Path $BuildOutputDir "build.log"
$previousErrorActionPreference = $null

Push-Location $ProjectRoot
try {
    $previousErrorActionPreference = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    python -m build --no-isolation --outdir $BuildOutputDir *> $BuildLogFile
    $exitCode = $LASTEXITCODE
    $ErrorActionPreference = $previousErrorActionPreference
    if ($exitCode -ne 0) {
        Write-Host "Build log tail:"
        Get-Content -Path $BuildLogFile -Tail 80
        Write-Error "Build failed with exit code $exitCode"
        exit 1
    }
    Write-Host "  OK: build completed (log: $BuildLogFile)"
}
finally {
    if ($null -ne $previousErrorActionPreference) {
        $ErrorActionPreference = $previousErrorActionPreference
    }
    Pop-Location
}

# List build artifacts
Write-Host "`nBuild artifacts:"
Get-ChildItem -Path $BuildOutputDir -File | Where-Object { $_.Name -like "*.whl" -or $_.Name -like "*.tar.gz" } | ForEach-Object {
    Write-Host "  $($_.Name) ($([math]::Round($_.Length / 1KB)) KB)"
}
Write-Host ""

# --- Step 5: Verify wheel contents ---
Write-Host "--- Step 5: Verify wheel contents ---"
$wheelFile = Get-ChildItem -Path $BuildOutputDir -Filter "*.whl" | Select-Object -First 1
if (-not $wheelFile) {
    Write-Error "No wheel file found in $BuildOutputDir"
    exit 1
}

$wheelContents = python -c "import zipfile; z=zipfile.ZipFile(r'$($wheelFile.FullName)'); [print(n) for n in z.namelist()]"
$streamlitApp = $wheelContents | Where-Object { $_ -like "psa/app/streamlit_app.py" }
$templateCount = ($wheelContents | Where-Object { $_ -like "psa/templates/**/*.j2" -or $_ -match "^psa/templates/.*\.j2$" }).Count

if (-not $streamlitApp) {
    Write-Error "Wheel missing psa/app/streamlit_app.py"
    exit 1
}
Write-Host "  OK: psa/app/streamlit_app.py present"

if ($templateCount -lt 20) {
    Write-Error "Wheel has only $templateCount templates (need >= 20)"
    exit 1
}
Write-Host "  OK: $templateCount templates found (>= 20)"
Write-Host ""

# --- Step 6: Final clean ---
# Allow Windows file locks from build/setuptools/antivirus/indexer to settle.
Start-Sleep -Seconds 5
Write-Host "--- Step 6: Final cleanup ---"
Invoke-CleanupWithRetry -Label "Final cleanup"

# Verify root is clean
$stale = @()
$checks = @(
    "polymer-sim-assistant-0.1.0",
    "src\polymer_sim_assistant.egg-info",
    ".pytest_cache",
    ".ruff_cache"
)
foreach ($c in $checks) {
    if (Test-Path (Join-Path $ProjectRoot $c)) {
        $stale += $c
    }
}
$pycacheDirs = Get-ChildItem -Path $ProjectRoot -Recurse -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -eq "__pycache__" }
if ($pycacheDirs) {
    $stale += "__pycache__"
}
if ($stale.Count -gt 0) {
    Write-Error "Stale artifacts remain: $($stale -join ', ')"
    exit 1
}

Write-Host ""
Write-Host "============================================"
Write-Host "  ALL CHECKS PASSED"
Write-Host "============================================"
Write-Host "Build artifacts: $BuildOutputDir"
Write-Host "  - $($wheelFile.Name)"
$sdistFile = Get-ChildItem -Path $BuildOutputDir -Filter "*.tar.gz" | Select-Object -First 1
if ($sdistFile) {
    Write-Host "  - $($sdistFile.Name)"
}
Write-Host ""
Write-Host "To install locally:"
Write-Host "  pip install $($wheelFile.FullName)"
