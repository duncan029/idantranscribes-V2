# idanTranscribes

Local audio, video, and media-URL transcription application powered by [`faster-whisper`](https://github.com/SYSTRAN/faster-whisper) (CTranslate2), FFmpeg, `yt-dlp`, and a PyQt6 desktop interface.

## Features

- **Local Audio & Video:** Supports `.mp3`, `.wav`, `.m4a`, `.flac`, `.ogg`, `.wma` and extracts 16 kHz mono WAV audio via FFmpeg for `.mp4`, `.avi`, `.mov`, `.mkv`, `.flv`, `.wmv`, and `.webm`.
- **Media URLs:** Downloads audio streams from supported web links using `yt-dlp` (with optional `aria2c` acceleration if installed).
- **Multiple Export Formats:** Writes `txt`, `json`, `vtt`, and `srt` outputs without reloading the Whisper model on save.
- **Desktop GUI & CLI:**
  - `gui.py` — PyQt6 interface with drag-and-drop, progress tracking, elapsed timer, and subprocess-backed Stop support via `worker.py`.
  - `transcriber.py` — Single-file / URL CLI and importable Python API.
  - `batch_transcriber.py` — Directory batch CLI reusing a single loaded model across files.
- **Optional Speaker Diarization:** Annotates segments with speaker labels via `pyannote.audio` when a Hugging Face token (`HF_TOKEN`) is provided.

## Project Structure

```text
.
├── transcriber.py               # Core AudioTranscriber engine, formatters, and CLI
├── batch_transcriber.py         # Batch directory transcription CLI
├── gui.py                       # PyQt6 desktop application and --worker dispatcher
├── worker.py                    # Subprocess-backed QThread worker for clean cancellation
├── benchmark.py                 # Stage-by-stage timing and SHA-256 verification script
├── build_windows.ps1            # Windows PyInstaller build script
├── idanTranscribes.spec         # PyInstaller spec
├── requirements.txt             # Core CLI & URL dependencies
├── requirements-gui.txt         # Core + PyQt6 desktop GUI dependencies
├── requirements-diarization.txt # Optional pyannote.audio / torch / torchaudio extras
├── requirements-build.txt       # PyInstaller build dependencies
└── tests/
    └── test_transcriber.py      # Unit tests for formatting, validation, and CLI/batch logic
```

## Setup

### 1. System Prerequisites

- **Python 3.10–3.13** (3.12 recommended; `faster-whisper` dependencies such as `av` and `onnxruntime` may lack prebuilt Windows wheels on newer Python releases).
- **FFmpeg** on `PATH` for video extraction, URL audio conversion, and diarization preprocessing.
- **Microsoft Visual C++ 2015–2022 Redistributable (x64)** on Windows for `ctranslate2.dll` (when running `requirements-gui.txt`, `transcriber.py` also falls back to the MSVC runtime DLLs bundled with PyQt6 if available).

### 2. Install Python Dependencies

Core CLI only:

```bash
pip install -r requirements.txt
```

Desktop GUI + CLI:

```bash
pip install -r requirements-gui.txt
```

Optional speaker diarization:

```bash
pip install -r requirements-diarization.txt
```

## Usage

### Desktop GUI

```bash
python gui.py
```

### Single File / URL CLI

```bash
python transcriber.py audio.mp3
python transcriber.py video.mp4 -o subtitles.srt -f srt -m small -l en
python transcriber.py "https://example.com/media" -o transcript.json -f json
```

### Batch CLI

```bash
python batch_transcriber.py "*.mp3" -d ./recordings -o ./transcripts -f srt -m base
```

### Running Tests

```bash
python -m unittest discover -s tests -v
```

## Known Limitations

- Whisper model weights (`tiny` through `large`) are downloaded on first use and cached locally; first-run transcription requires internet access unless weights are already cached.
- Speaker diarization requires `pyannote.audio`, `torchaudio`, and accepting the gated model terms on Hugging Face with a valid `HF_TOKEN`.
- Batch processing is currently available via `batch_transcriber.py` (CLI) rather than the GUI.
