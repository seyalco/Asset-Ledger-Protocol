<#
.SYNOPSIS
    Windows Installer & Uninstaller for Asset Ledger Protocol (git-alp).
.EXAMPLE
    irm https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/install.ps1 | iex
    .\install.ps1 -DesktopShortcut
    .\install.ps1 -Uninstall
#>
[CmdletBinding()]
param(
    [switch]$Uninstall,
    [switch]$PurgeConfig,
    [switch]$DesktopShortcut,
    [string]$InstallDir = "$env:LOCALAPPDATA\ALP",
    [string]$Repo = "seyalco/Asset-Ledger-Protocol",
    [string]$Version = "latest",
    [string]$LocalFile = ""
)

$ErrorActionPreference = "Stop"

function Remove-FromUserPath {
    param([string]$DirToRemove)
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not $userPath) { return }
    $parts = $userPath.Split(";") | Where-Object { $_ -and ($_.TrimEnd("\") -ne $DirToRemove.TrimEnd("\")) }
    [Environment]::SetEnvironmentVariable("Path", ($parts -join ";"), "User")
}

function Add-ToUserPath {
    param([string]$DirToAdd)
    $userPath = [Environment]::GetEnvironmentVariable("Path", "User")
    $parts = @()
    if ($userPath) { $parts = $userPath.Split(";") | Where-Object { $_ } }
    if ($parts -notcontains $DirToAdd) {
        $newPath = ($parts + $DirToAdd) -join ";"
        [Environment]::SetEnvironmentVariable("Path", $newPath, "User")
        Write-Host "[ALP] Added $DirToAdd to User PATH."
    }
}

if ($Uninstall) {
    Write-Host "[ALP] Uninstalling Asset Ledger Protocol (git-alp)..."
    foreach ($f in @("git-alp", "git-alp.cmd", "git-alp.bat")) {
        $p = Join-Path $InstallDir $f
        if (Test-Path $p) {
            Remove-Item -Force $p
            Write-Host "[ALP] Removed $p"
        }
    }
    if ((Test-Path $InstallDir) -and ((Get-ChildItem $InstallDir | Measure-Object).Count -eq 0)) {
        Remove-Item -Force $InstallDir
    }
    Remove-FromUserPath -DirToRemove $InstallDir

    if (Get-Command git -ErrorAction SilentlyContinue) {
        git config --global --unset-all alias.alp 2>$null | Out-Null
        Write-Host "[ALP] Removed global Git alias alias.alp."
    }

    $desktop = [Environment]::GetFolderPath("Desktop")
    $lnk = Join-Path $desktop "ALP Studio.lnk"
    if (Test-Path $lnk) {
        Remove-Item -Force $lnk
        Write-Host "[ALP] Removed Desktop shortcut: $lnk"
    }

    if ($PurgeConfig) {
        $alpDir = if ($env:ALP_HOME) { $env:ALP_HOME } else { Join-Path $env:USERPROFILE ".alp" }
        if (Test-Path $alpDir) {
            Remove-Item -Recurse -Force $alpDir
            Write-Host "[ALP] Purged config directory: $alpDir"
        }
    }
    Write-Host "[ALP] Uninstall complete."
    return
}

# Install flow
if (-not (Get-Command python -ErrorAction SilentlyContinue) -and -not (Get-Command python3 -ErrorAction SilentlyContinue)) {
    Write-Warning "[ALP] Python 3 was not found in PATH. Please install Python 3.8+ from python.org."
}

$scriptDir = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
if (-not $LocalFile -and (Test-Path (Join-Path $scriptDir "git-alp"))) {
    $LocalFile = Join-Path $scriptDir "git-alp"
}

$tmpDir = Join-Path ([System.IO.Path]::GetTempPath()) ("alp_install_" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $tmpDir | Out-Null

try {
    $staged = Join-Path $tmpDir "git-alp"
    if ($LocalFile) {
        Copy-Item -Path $LocalFile -Destination $staged -Force
        $localSums = Join-Path $scriptDir "SHA256SUMS.txt"
        if (Test-Path $localSums) {
            $match = Select-String -Path $localSums -Pattern '^([0-9a-fA-F]{64})\s+\.?/?git-alp$' | Select-Object -First 1
            if ($match) {
                $expected = $match.Matches.Groups[1].Value.ToLower()
                $actual = (Get-FileHash -Path $staged -Algorithm SHA256).Hash.ToLower()
                if ($actual -ne $expected) {
                    throw "SECURITY ERROR: SHA-256 mismatch! Expected $expected, got $actual"
                }
                Write-Host "[ALP] Verified SHA-256: $actual"
            }
        }
    } else {
        $baseUrl = if ($Version -eq "latest") {
            "https://github.com/$Repo/releases/latest/download"
        } else {
            "https://github.com/$Repo/releases/download/$Version"
        }
        Write-Host "[ALP] Downloading git-alp from $baseUrl/git-alp..."
        Invoke-WebRequest -Uri "$baseUrl/git-alp" -OutFile $staged -UseBasicParsing

        $sumsFile = Join-Path $tmpDir "SHA256SUMS.txt"
        try {
            Invoke-WebRequest -Uri "$baseUrl/SHA256SUMS.txt" -OutFile $sumsFile -UseBasicParsing
            $match = Select-String -Path $sumsFile -Pattern '^([0-9a-fA-F]{64})\s+\.?/?git-alp$' | Select-Object -First 1
            if ($match) {
                $expected = $match.Matches.Groups[1].Value.ToLower()
                $actual = (Get-FileHash -Path $staged -Algorithm SHA256).Hash.ToLower()
                if ($actual -ne $expected) {
                    Remove-Item -Force $staged
                    throw "SECURITY ERROR: SHA-256 mismatch! Expected $expected, got $actual"
                }
                Write-Host "[ALP] SHA-256 verified: $actual"
            }
        } catch {
            if ($_.Exception.Message -like "SECURITY ERROR*") { throw }
            Write-Host "[ALP] Note: SHA256SUMS.txt unavailable; continuing."
        }
    }

    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
    $targetBin = Join-Path $InstallDir "git-alp"
    Copy-Item -Path $staged -Destination $targetBin -Force

    $cmdWrapper = Join-Path $InstallDir "git-alp.cmd"
    "@echo off`r`npython `"%~dp0git-alp`" %*`r`n" | Set-Content -Path $cmdWrapper -Encoding ASCII

    Add-ToUserPath -DirToAdd $InstallDir

    if (Get-Command git -ErrorAction SilentlyContinue) {
        $gitAliasTarget = $cmdWrapper.Replace("\", "/")
        git config --global alias.alp "!$gitAliasTarget"
        Write-Host "[ALP] Registered global Git alias: git alp -> $gitAliasTarget"
    }

    if ($DesktopShortcut) {
        $desktop = [Environment]::GetFolderPath("Desktop")
        $lnkPath = Join-Path $desktop "ALP Studio.lnk"
        $wsh = New-Object -ComObject WScript.Shell
        $sc = $wsh.CreateShortcut($lnkPath)
        $sc.TargetPath = $cmdWrapper
        $sc.Arguments = "gui"
        $sc.WorkingDirectory = $env:USERPROFILE
        $sc.Description = "Launch Asset Ledger Protocol (ALP Studio Web GUI)"
        $sc.Save()
        Write-Host "[ALP] Created Desktop shortcut: $lnkPath"
    }

    Write-Host "[ALP] Installation complete! Open a new terminal and run: git alp --help"
} finally {
    Remove-Item -Recurse -Force -ErrorAction SilentlyContinue $tmpDir
}
