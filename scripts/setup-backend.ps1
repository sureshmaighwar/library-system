# Prepare the Python environment for the Django backend on Windows.
#
# Creates a virtualenv in `.venv` and installs `backend\requirements.txt`.
# Safe to run more than once: an existing environment is reused and only the
# requirements are refreshed.
#
#   powershell -ExecutionPolicy Bypass -File scripts\setup-backend.ps1
#

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Venv = Join-Path $Root ".venv"
$Requirements = Join-Path $Root "backend\requirements.txt"

Set-Location $Root

$Python = "python"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    $Python = "py"
}

Write-Host "Creating the virtualenv in .venv"
& $Python -m venv $Venv
if ($LASTEXITCODE -ne 0) {
    throw "Could not create the virtualenv. Install Python 3.11+ and enable the venv module."
}

$VenvPython = Join-Path $Venv "Scripts\python.exe"

Write-Host "Installing the backend requirements"
& $VenvPython -m pip install --quiet --upgrade pip
& $VenvPython -m pip install --quiet -r $Requirements

Write-Host "The backend environment is ready."
