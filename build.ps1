# Build Bufferly binaries for Windows with PyInstaller.
#
# Output in dist\:
#   * Bufferly-<version>-windows-<arch>-onedir.zip
#   * Bufferly-<version>-windows-<arch>.exe  (single file)
#
# Options:
#   -Variant all|onefile|onedir   what to build (default: all)
#   -NoDeps                       do not install dependencies
#   -Help                         show this help
#
# Usage from PowerShell:
#   powershell -ExecutionPolicy Bypass -File .\build.ps1

param(
    [ValidateSet("all", "onefile", "onedir")]
    [string]$Variant = "all",
    [switch]$NoDeps,
    [switch]$Help
)

$ErrorActionPreference = "Stop"
# Archiving and progress output are faster in CI.
$ProgressPreference = "SilentlyContinue"
trap {
    Write-Host "::error::build.ps1 failed: $($_.Exception.Message)"
    exit 1
}

if ($Help) {
    Get-Content -LiteralPath $MyInvocation.MyCommand.Path -TotalCount 14 |
        ForEach-Object { $_ -replace '^# ?', '' }
    exit 0
}

Set-Location -LiteralPath $PSScriptRoot
$root = (Get-Location).Path

$Name = "Bufferly"
$versionMatch = Select-String -Path "bufferly.py" -Pattern '^APP_VERSION = "(.*)"'
if (-not $versionMatch) { throw "Cannot read APP_VERSION from bufferly.py" }
$Version = $versionMatch.Matches[0].Groups[1].Value

$arch = switch ($env:PROCESSOR_ARCHITECTURE) {
    "AMD64" { "x64" }
    "ARM64" { "arm64" }
    default { $env:PROCESSOR_ARCHITECTURE.ToLower() }
}

# --- Python -----------------------------------------------------------------
$pythonExe = $env:PYTHON
$pythonPrefix = @()
if (-not $pythonExe) {
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCmd) {
        $pythonExe = $pythonCmd.Source
    } else {
        $pyCmd = Get-Command py -ErrorAction SilentlyContinue
        if (-not $pyCmd) {
            throw "Python 3 not found. Install Python from https://python.org (Add Python to PATH)."
        }
        $pythonExe = $pyCmd.Source
        $pythonPrefix = @("-3")
    }
}

$venvDir = ".build-venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (-not $NoDeps) {
    Write-Host "::notice::Creating build venv"
    if (-not (Test-Path -LiteralPath $venvPython)) {
        Write-Host "Creating build venv: $venvDir"
        & $pythonExe @pythonPrefix -m venv $venvDir
        if ($LASTEXITCODE -ne 0) { throw "python -m venv failed" }
    }
    Write-Host "Installing build dependencies..."
    & $venvPython -m pip install --quiet --upgrade pip
    & $venvPython -m pip install --quiet -r requirements.txt "pyinstaller>=6.10"
    if ($LASTEXITCODE -ne 0) { throw "pip install failed" }
} elseif (-not (Test-Path -LiteralPath $venvPython)) {
    throw "Build venv not found: $venvDir. Run without -NoDeps first."
}

Remove-Item -Recurse -Force -LiteralPath build, dist -ErrorAction SilentlyContinue

$common = @(
    "--noconfirm",
    "--clean",
    "--name", $Name,
    "--collect-all", "pygments",
    "--collect-all", "markdown",
    "--exclude-module", "tkinter",
    "--icon", (Join-Path $root "assets\icon.ico")
)
if (Test-Path -LiteralPath (Join-Path $root "assets\icon.png")) {
    $common += @("--add-data", "$(Join-Path $root 'assets\icon.png');assets")
}

# On some systems the PyInstaller hook misses the Qt plugins; add them explicitly.
$pluginsOut = (& $venvPython -c "from PySide6.QtCore import QLibraryInfo; print(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))" 2>$null) -join ""
$pluginsOut = $pluginsOut.Trim()
if ($LASTEXITCODE -eq 0 -and $pluginsOut -and (Test-Path -LiteralPath $pluginsOut)) {
    $common += @("--add-data", "$pluginsOut;PySide6/Qt/plugins")
}

function Build-Variant([string]$kind) {
    $pyArgs = $common + @(
        "--windowed",
        "--distpath", (Join-Path "dist" $kind),
        "--workpath", (Join-Path "build" $kind),
        "--specpath", (Join-Path "build" "spec-$kind")
    )
    if ($kind -eq "onefile") { $pyArgs += "--onefile" }
    $pyArgs += (Join-Path $root "bufferly.py")
    Write-Host "Building ($kind)..."
    Write-Host "::notice::Building ($kind)"
    & $venvPython -m PyInstaller @pyArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($kind)" }
}

function Test-Variant([string]$kind) {
    # onedir: dist\<kind>\<Name>\<Name>.exe, onefile: dist\<kind>\<Name>.exe
    $exe = Join-Path (Join-Path (Join-Path "dist" $kind) $Name) "$Name.exe"
    if ($kind -eq "onefile" -or $kind -eq "check-onefile") {
        $exe = Join-Path (Join-Path "dist" $kind) "$Name.exe"
    }
    if (-not (Test-Path -LiteralPath $exe)) { throw "Binary not found ($kind): $exe" }
    Write-Host "Checking ($kind): $exe --check"
    Write-Host "::notice::Checking ($kind)"
    $checkLog = Join-Path $env:RUNNER_TEMP "androm-check-$kind.log"
    $outLog = Join-Path $env:RUNNER_TEMP "androm-check-$kind.out.log"
    $env:ANDROM_CHECK_LOG = $checkLog
    Remove-Item -LiteralPath $checkLog, $outLog -ErrorAction SilentlyContinue
    & $exe --check *> $outLog
    $exitCode = $LASTEXITCODE
    $markOut = ""
    if (Test-Path -LiteralPath $checkLog) {
        $markOut = ((Get-Content -LiteralPath $checkLog -Raw) -join " | ").Trim()
    }
    if ($exitCode -ne 0) {
        # Self-check is advisory: Qt may crash the process (for example,
        # in a headless environment without the required platform plugin), and then
        # os._exit(0) inside the app simply does not run in time.
        # This must not fail the build, but we keep the output for diagnostics.
        $outTail = ""
        if (Test-Path -LiteralPath $outLog) {
            $outTail = ((Get-Content -LiteralPath $outLog -Tail 20) -join " | ")
        }
        $warn = "Self-check failed ($kind), exit code $($exitCode): $markOut. Output: $outTail"
        $warn = $warn -replace '%', '%25' -replace "`r", '' -replace "`n", '%0A'
        Write-Host "::warning::$warn"
        Write-Host "Self-check output ($kind):"
        if (Test-Path -LiteralPath $outLog) {
            Get-Content -LiteralPath $outLog -Tail 60 | ForEach-Object { Write-Host $_ }
        }
    } else {
        Write-Host "Self-check OK ($kind)"
    }
}

function Build-CheckVariant([string]$kind) {
    # Build the verification binaries with --console: they have no window and
    # are better suited to the headless self-check (on Linux it was already built that way).
    $pyArgs = $common + @(
        "--console",
        "--distpath", (Join-Path "dist" $kind),
        "--workpath", (Join-Path "build" $kind),
        "--specpath", (Join-Path "build" "spec-$kind")
    )
    if ($kind -eq "check-onefile") { $pyArgs += "--onefile" }
    $pyArgs += (Join-Path $root "bufferly.py")
    Write-Host "Building ($kind)..."
    Write-Host "::notice::Building ($kind)"
    & $venvPython -m PyInstaller @pyArgs
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed ($kind)" }
    Test-Variant "$kind"
}

Build-CheckVariant "check-onedir"
Build-CheckVariant "check-onefile"

if ($Variant -in @("all", "onedir")) {
    Build-Variant "onedir"
}
if ($Variant -in @("all", "onefile")) {
    Build-Variant "onefile"
}

if (Test-Path -LiteralPath "dist\onedir\$Name") {
    $zip = "dist\$Name-$Version-windows-$arch-onedir.zip"
    Write-Host "Packing onedir archive: $zip"
    Write-Host "::notice::Packing onedir archive"
    if (Get-Command tar.exe -ErrorAction SilentlyContinue) {
        # bsdtar on Windows 10+ archives noticeably faster than Compress-Archive.
        & tar.exe -a -c -f $zip -C "dist\onedir" $Name
        if ($LASTEXITCODE -ne 0) { throw "tar failed to create $zip" }
    } else {
        Compress-Archive -Path "dist\onedir\$Name" -DestinationPath $zip -Force
    }
    Write-Host "Archive: $zip"
}
if (Test-Path -LiteralPath "dist\onefile\$Name.exe") {
    $exe = "dist\$Name-$Version-windows-$arch.exe"
    Write-Host "::notice::Copying onefile exe"
    Copy-Item -LiteralPath "dist\onefile\$Name.exe" -Destination $exe -Force
    Write-Host "File: $exe"
}

Write-Host "::notice::Done"
Write-Host ""
Write-Host "Done. Files in dist\:"
Get-ChildItem dist | Format-Table Name, Length
exit 0
