<#
.SYNOPSIS
    Safely clean all build/test/cache artifacts from the project root.
.DESCRIPTION
    Removes dist/, build/, staging dirs, egg-info, caches, and __pycache__.
    Only operates within D:\polymer-sim-assistant. Idempotent and safe to run repeatedly.
    Uses retry/backoff plus a leaf-first fallback for Windows file locking.
    Throws if any path cannot be deleted after all retries.
#>
[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectRoot = (Resolve-Path -LiteralPath (Split-Path -Parent $PSScriptRoot)).Path.TrimEnd("\")
$ExpectedRoot = "D:\polymer-sim-assistant"
if (-not $ProjectRoot.Equals($ExpectedRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "SAFETY: Refusing to clean unexpected project root '$ProjectRoot'. Expected '$ExpectedRoot'."
}

$DelayScheduleMs = @(300, 600, 1000, 1500, 2000, 3000, 4000, 5000, 7000, 10000, 15000, 20000)
$MaxRetries = $DelayScheduleMs.Count

function Assert-ProjectPath {
    param([string]$Path)

    $resolved = Resolve-Path -LiteralPath $Path -ErrorAction SilentlyContinue
    if (-not $resolved) {
        return $null
    }

    $resolvedStr = $resolved.Path.TrimEnd("\")
    $rootWithSlash = "$ProjectRoot\"
    if (
        -not $resolvedStr.Equals($ProjectRoot, [System.StringComparison]::OrdinalIgnoreCase) -and
        -not $resolvedStr.StartsWith($rootWithSlash, [System.StringComparison]::OrdinalIgnoreCase)
    ) {
        throw "SAFETY: Refusing to delete '$resolvedStr' because it is not under '$ProjectRoot'."
    }

    return $resolvedStr
}

function Clear-TransientAttributes {
    param([System.IO.FileSystemInfo]$Item)

    if (-not $Item) { return }

    try {
        $attrs = $Item.Attributes
        $attrs = $attrs -band (-bnot [System.IO.FileAttributes]::ReadOnly)
        $attrs = $attrs -band (-bnot [System.IO.FileAttributes]::Hidden)
        $attrs = $attrs -band (-bnot [System.IO.FileAttributes]::System)
        $Item.Attributes = $attrs
    }
    catch {}
}

function Clear-AttributesRecursive {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) { return }

    Get-ChildItem -LiteralPath $Path -Recurse -Force -ErrorAction SilentlyContinue | ForEach-Object {
        Clear-TransientAttributes -Item $_
    }

    $item = Get-Item -LiteralPath $Path -Force -ErrorAction SilentlyContinue
    Clear-TransientAttributes -Item $item
}

function Remove-ItemLeafFirst {
    param([string]$Path)

    if (-not (Test-Path -LiteralPath $Path)) { return }

    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if (-not $item.PSIsContainer) {
        Remove-Item -LiteralPath $Path -Force -ErrorAction Stop
        return
    }

    Get-ChildItem -LiteralPath $Path -Recurse -Force -File -ErrorAction SilentlyContinue |
        Sort-Object -Property FullName -Descending |
        ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction Stop
        }

    Get-ChildItem -LiteralPath $Path -Recurse -Force -Directory -ErrorAction SilentlyContinue |
        Sort-Object -Property @{ Expression = { $_.FullName.Length }; Descending = $true } |
        ForEach-Object {
            Remove-Item -LiteralPath $_.FullName -Force -ErrorAction Stop
        }

    Remove-Item -LiteralPath $Path -Force -ErrorAction Stop
}

function Remove-ItemSafe {
    param([string]$Path, [switch]$Recurse)

    $resolved = Assert-ProjectPath -Path $Path
    if (-not $resolved) { return }

    $lastError = ""
    $totalAttempts = 0
    for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
        $totalAttempts++
        Clear-AttributesRecursive -Path $resolved

        try {
            Remove-Item -LiteralPath $resolved -Recurse:$Recurse -Force -ErrorAction Stop
            Write-Host "  Removed: $resolved"
            return
        }
        catch {
            $lastError = $_.Exception.Message
            if ($Recurse -and (Test-Path -LiteralPath $resolved -PathType Container)) {
                try {
                    Clear-AttributesRecursive -Path $resolved
                    Remove-ItemLeafFirst -Path $resolved
                    Write-Host "  Removed: $resolved"
                    return
                }
                catch {
                    $lastError = $_.Exception.Message
                }
            }
            Start-Sleep -Milliseconds $DelayScheduleMs[$attempt - 1]
        }
    }

    Start-Sleep -Seconds 5
    Clear-AttributesRecursive -Path $resolved
    $totalAttempts++
    try {
        if ($Recurse -and (Test-Path -LiteralPath $resolved -PathType Container)) {
            Remove-ItemLeafFirst -Path $resolved
        }
        else {
            Remove-Item -LiteralPath $resolved -Recurse:$Recurse -Force -ErrorAction Stop
        }
        Write-Host "  Removed: $resolved"
        return
    }
    catch {
        $lastError = $_.Exception.Message
    }

    throw "FAILED to remove after $totalAttempts attempts: $resolved`n  Last error: $lastError"
}

Write-Host "Cleaning build artifacts in: $ProjectRoot"
Push-Location $ProjectRoot
try {
    $dirs = @(
        "dist",
        "build",
        "polymer-sim-assistant-0.1.0",
        "src\polymer_sim_assistant.egg-info",
        ".pytest_cache",
        ".ruff_cache"
    )
    foreach ($d in $dirs) {
        Remove-ItemSafe -Path $d -Recurse
    }

    Get-ChildItem -Path "." -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -match "^polymer-sim-assistant-\d+\.\d+\.\d+$" } |
        ForEach-Object {
            Remove-ItemSafe -Path $_.FullName -Recurse
        }

    Get-ChildItem -Path "." -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like "pytest-cache-files-*" } |
        ForEach-Object {
            Remove-ItemSafe -Path $_.FullName -Recurse
        }

    Get-ChildItem -Path "." -Recurse -Directory -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -eq "__pycache__" } |
        ForEach-Object {
            Remove-ItemSafe -Path $_.FullName -Recurse
        }

    Get-ChildItem -Path "." -Recurse -File -Filter "*.pyc" -ErrorAction SilentlyContinue |
        ForEach-Object {
            Remove-ItemSafe -Path $_.FullName
        }

    Get-ChildItem -Path "." -File -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -like ".coverage*" } |
        ForEach-Object {
            Remove-ItemSafe -Path $_.FullName
        }

    $distPath = Join-Path $ProjectRoot "dist"
    if (Test-Path -LiteralPath $distPath) {
        Get-ChildItem -LiteralPath $distPath -Directory -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -like "tmp*" } |
            ForEach-Object {
                Remove-ItemSafe -Path $_.FullName -Recurse
            }
    }

    $gitkeep = Join-Path $ProjectRoot "outputs\.gitkeep"
    if (-not (Test-Path -LiteralPath $gitkeep)) {
        $outputsDir = Join-Path $ProjectRoot "outputs"
        if (-not (Test-Path -LiteralPath $outputsDir)) {
            New-Item -Path $outputsDir -ItemType Directory -Force | Out-Null
        }
        New-Item -Path $gitkeep -ItemType File -Force | Out-Null
        Write-Host "  Restored: outputs\.gitkeep"
    }

    Write-Host "`nCleanup complete. Project root is clean."
}
finally {
    Pop-Location
}
