$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = if ($env:PYTHON_EXE) { $env:PYTHON_EXE } else { 'python' }

Write-Host 'Checking PyInstaller and GUI dependencies...'
& $python -m pip install -r requirements-gui.txt -r requirements-build.txt

$distDir = Join-Path $root 'dist'
$buildDir = Join-Path $root 'build'
if (Test-Path $distDir) { Remove-Item $distDir -Recurse -Force }
if (Test-Path $buildDir) { Remove-Item $buildDir -Recurse -Force }

Write-Host 'Building idanTranscribes Windows executable...'
& $python -m PyInstaller --clean --noconfirm idanTranscribes.spec

Write-Host ''
Write-Host 'Build complete: dist\idanTranscribes\idanTranscribes.exe' -ForegroundColor Green
