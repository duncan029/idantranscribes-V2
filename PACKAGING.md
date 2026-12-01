# Packaging idanTranscribes for Windows

`idanTranscribes` can be bundled as a standalone Windows folder executable using PyInstaller.

## Prerequisites

1. Python 3.10+ on `PATH` (or set `$env:PYTHON_EXE = "C:\path\to\python.exe"`).
2. `ffmpeg` (and optionally `ffprobe`) on `PATH` if you want them bundled next to the executable.
3. Optional application icons placed at `assets/icon.png` and `assets/icon.ico`.

## Build Steps

Install runtime and build packages:

```powershell
python -m pip install -r requirements-gui.txt -r requirements-build.txt
```

Run the build script:

```powershell
powershell -ExecutionPolicy Bypass -File .\build_windows.ps1
```

This runs `idanTranscribes.spec` against `gui.py` and writes the packaged application to:

- `dist/idanTranscribes/idanTranscribes.exe`

> Note: Whisper model weights are still downloaded on first run and cached locally by `faster-whisper`. Optional speaker diarization (`pyannote.audio`) is not included in the base GUI build unless installed in the build environment.
