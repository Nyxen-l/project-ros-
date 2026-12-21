param(
    [switch]$WithMcp,
    [switch]$NoLaunch
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$venvPython = Join-Path $repoRoot ".venv\Scripts\python.exe"

try {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw "The Python launcher 'py' was not found. Install Python 3.11 or newer from python.org and enable the Python launcher."
    }

    $pythonVersion = & py -3 --version
    if ($LASTEXITCODE -ne 0 -or $pythonVersion -notmatch "Python (\d+)\.(\d+)") {
        throw "Python 3.11 or newer was not found. Install a supported Python version, then run this installer again."
    }
    $pythonMajor = [int]$Matches[1]
    $pythonMinor = [int]$Matches[2]
    if ($pythonMajor -lt 3 -or ($pythonMajor -eq 3 -and $pythonMinor -lt 11)) {
        throw "ROSE requires Python 3.11 or newer. Detected: $pythonVersion"
    }

    if (-not (Test-Path $venvPython)) {
        Write-Host "Creating the ROSE virtual environment..."
        & py -3 -m venv (Join-Path $repoRoot ".venv")
        if ($LASTEXITCODE -ne 0) {
            throw "Could not create the virtual environment."
        }
    }

    $extras = ".[desktop]"
    if ($WithMcp) {
        $extras = ".[desktop,mcp]"
    }

    Write-Host "Installing ROSE and its desktop dependencies..."
    Push-Location $repoRoot
    try {
        & $venvPython -m pip install -e $extras
        if ($LASTEXITCODE -ne 0) {
            throw "ROSE dependency installation failed. Check your network connection and try again."
        }

        & $venvPython -m rose --version
        if ($LASTEXITCODE -ne 0) {
            throw "ROSE installed but its startup check failed."
        }

        Write-Host "ROSE is installed in .venv."
        if (-not $NoLaunch) {
            Write-Host "Opening the ROSE launcher..."
            & $venvPython -m rose --launcher
            if ($LASTEXITCODE -ne 0) {
                throw "The ROSE launcher exited with an error. Check the Python and PyQt6 installation."
            }
        }
    }
    finally {
        Pop-Location
    }
}
catch {
    Write-Error $_
    exit 1
}
