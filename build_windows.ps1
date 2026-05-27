$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$python = 'c:\python314\python.exe'

$pyinstaller = Get-Command pyinstaller -ErrorAction SilentlyContinue
if (-not $pyinstaller) {
    Write-Host 'PyInstaller not found. Installing build dependencies...'
    & $python -m pip install -r requirements-build.txt
}

Write-Host 'Ensuring runtime dependencies are installed for packaging...'
& $python -m pip install -r requirements.txt -r requirements-build.txt
& $python -m pip install -r requirements_gui.txt

$distDir = Join-Path $root 'dist'
$buildDir = Join-Path $root 'build'
if (Test-Path $distDir) { Remove-Item $distDir -Recurse -Force }
if (Test-Path $buildDir) { Remove-Item $buildDir -Recurse -Force }

$launcherArgs = @(
    '--clean',
    '--noconfirm',
    '--add-data', 'logo/idanTranscribes.png;logo',
    '--icon', 'logo/idanTranscribes.ico'
)

$qtArgs = @(
    '--clean',
    '--noconfirm',
    '--add-data', 'logo/idanTranscribes.png;logo',
    '--icon', 'logo/idanTranscribes.ico',
    '--collect-all', 'PyQt6'
)

$ffmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
if ($ffmpeg) {
    $ffmpegDir = Split-Path $ffmpeg.Source
    $ffprobe = Join-Path $ffmpegDir 'ffprobe.exe'
    $launcherArgs += @('--add-binary', "$($ffmpeg.Source);.")
    if (Test-Path $ffprobe) {
        $launcherArgs += @('--add-binary', "$ffprobe;.")
    }
}
else {
    Write-Warning 'ffmpeg was not found on PATH; the packaged app will rely on a system ffmpeg install.'
}

Write-Host 'Building launcher executable...'
& $python -m PyInstaller @launcherArgs '--name' 'idanTranscribesLauncher' 'launcher_gui.py'

Write-Host 'Building Qt GUI executable...'
& $python -m PyInstaller @qtArgs '--windowed' '--name' 'idanTranscribes' 'transcriber_gui_qt.py'

Write-Host ''
Write-Host 'Build complete.' -ForegroundColor Green
Write-Host 'Launcher: dist\idanTranscribesLauncher\idanTranscribesLauncher.exe'
Write-Host 'GUI:      dist\idanTranscribes\idanTranscribes.exe'
