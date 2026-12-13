# Install Bufferly on Windows.
#
# Options:
#   -Autostart   start with the session (shortcut in the "Startup" folder)
#   -NoDeps      do not install Python dependencies
#   -Help        show this help
#
# Run from PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\install.ps1

param(
    [switch]$Autostart,
    [switch]$NoDeps,
    [switch]$Help
)

$ErrorActionPreference = "Stop"

if ($Help) {
    Get-Content $MyInvocation.MyCommand.Path | Select-Object -First 14 |
        ForEach-Object { $_ -replace '^# ?', '' }
    exit 0
}

$sourceDir = $PSScriptRoot
if (-not $sourceDir) { $sourceDir = (Get-Location).Path }

$dataDir = Join-Path $env:LOCALAPPDATA "Bufferly"
$venvDir = Join-Path $dataDir "venv"
$binDir = Join-Path $env:LOCALAPPDATA "Programs\Bufferly"

Write-Host "Data directory: $dataDir"
New-Item -ItemType Directory -Force -Path $dataDir, $binDir | Out-Null

# --- Python ---------------------------------------------------------------
$pythonExe = $null
$pythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonExe = (Get-Command py).Source
    $pythonArgs = @("-3")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonExe = (Get-Command python).Source
}
if (-not $pythonExe) {
    throw "Python 3 not found. Install Python from https://python.org (enable Add Python to PATH during installation)."
}

$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (-not $NoDeps) {
    if (-not (Test-Path $venvPython)) {
        Write-Host "Creating virtual environment: $venvDir"
        & $pythonExe @pythonArgs -m venv $venvDir
    }
    Write-Host "Installing dependencies (PySide6, Pygments, markdown, cryptography, PyYAML)…"
    & $venvPython -m pip install --upgrade pip | Out-Null
    & $venvPython -m pip install -r (Join-Path $sourceDir "requirements.txt")
}

if (-not (Test-Path $venvPython)) {
    throw "Virtual environment not found: $venvDir. Run the installation without --no-deps."
}

if ($NoDeps) {
    & $venvPython -c "import yaml" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Note: PyYAML is missing from the virtual environment."
        Write-Host "Install the dependencies with:"
        Write-Host "  `"$venvPython`" -m pip install -r `"$sourceDir\requirements.txt`""
    }
}

Copy-Item -Path (Join-Path $sourceDir "devops-notepad.py") `
    -Destination (Join-Path $dataDir "devops-notepad.py") -Force
Copy-Item -Path (Join-Path $sourceDir "i18n.py") `
    -Destination (Join-Path $dataDir "i18n.py") -Force
$assetsDir = Join-Path $dataDir "assets"
New-Item -ItemType Directory -Force -Path $assetsDir | Out-Null
Copy-Item -Path (Join-Path $sourceDir "assets\icon.png") `
    -Destination (Join-Path $assetsDir "icon.png") -Force
Copy-Item -Path (Join-Path $sourceDir "assets\icon.ico") `
    -Destination (Join-Path $assetsDir "icon.ico") -Force

# --- launcher -------------------------------------------------------------
$launcher = Join-Path $binDir "Bufferly.bat"
$pythonw = Join-Path $venvDir "Scripts\pythonw.exe"
$appFile = Join-Path $dataDir "devops-notepad.py"
$content = "@echo off`r`n`"$pythonw`" `"$appFile`" %*`r`n"
Set-Content -Path $launcher -Value $content -Encoding ASCII
Write-Host "Launcher: $launcher"

function New-Shortcut([string]$Path, [string]$Target) {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($Path)
    $shortcut.TargetPath = $Target
    $shortcut.WorkingDirectory = $dataDir
    $shortcut.Description = "Bufferly"
    $iconFile = Join-Path $dataDir "assets\icon.ico"
    if (Test-Path -LiteralPath $iconFile) {
        $shortcut.IconLocation = $iconFile
    } else {
        $shortcut.IconLocation = "$env:SystemRoot\System32\notepad.exe,0"
    }
    $shortcut.Save()
}

# --- Start menu -----------------------------------------------------------
try {
    $startMenu = [Environment]::GetFolderPath("Programs")
    New-Shortcut (Join-Path $startMenu "Bufferly.lnk") $launcher
    Write-Host "Start menu shortcut: $(Join-Path $startMenu 'Bufferly.lnk')"
} catch {
    Write-Warning "Could not create the Start menu shortcut: $_"
}

# --- autostart ------------------------------------------------------------
if ($Autostart) {
    try {
        $startup = [Environment]::GetFolderPath("Startup")
        New-Shortcut (Join-Path $startup "Bufferly.lnk") $launcher
        Write-Host "Autostart: $(Join-Path $startup 'Bufferly.lnk')"
    } catch {
        Write-Warning "Could not set up autostart: $_"
    }
}

Write-Host ""
Write-Host "Done. Launch: $launcher"
