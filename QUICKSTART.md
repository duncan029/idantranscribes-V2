# Quick Start Guide

## 1. Install Dependencies (First Time Only)

```bash
pip install -r requirements.txt
```

Also install FFmpeg:
- **Windows**: `choco install ffmpeg` (or download from ffmpeg.org)
- **Mac**: `brew install ffmpeg`
- **Linux**: `sudo apt-get install ffmpeg`

## 2. Transcribe Your First File

### Audio File
```bash
python transcriber.py myaudio.mp3
```
Output: `myaudio.txt`

### Video File
```bash
python transcriber.py myvideo.mp4
```
Output: `myvideo.txt`

## 3. Common Commands

### Get subtitles from a video
```bash
python transcriber.py video.mp4 -o subs.srt -f srt
```

### Specify output location
```bash
python transcriber.py audio.mp3 -o /path/to/output.txt
```

### Use GPU for faster processing
```bash
python transcriber.py audio.mp3 -d cuda
```

### Faster transcription (less accurate)
```bash
python transcriber.py audio.mp3 -m tiny
```

### Better accuracy (slower)
```bash
python transcriber.py audio.mp3 -m medium
```

### Specify language
```bash
python transcriber.py audio.mp3 -l en
```

## 4. Batch Process Multiple Files

```bash
# Transcribe all MP3s in current directory
python batch_transcriber.py '*.mp3'

# Transcribe all MP4s in Videos folder
python batch_transcriber.py '*.mp4' -d Videos -o transcripts

# Use faster model for batch
python batch_transcriber.py '*.mp3' -m base
```

## 5. Use as Python Module

```python
from transcriber import AudioTranscriber

transcriber = AudioTranscriber()
result = transcriber.transcribe('myaudio.mp3')
transcriber.save_transcription(result, 'output.txt')
```

## Tips

- **First run**: Will download the model (~140MB for 'base')
- **GPU**: Much faster if you have NVIDIA GPU with CUDA
- **Model size**: `tiny` (39MB) vs `large` (1.5GB) - trade-off speed vs accuracy
- **Language**: Specify language with `-l en` for faster, more accurate results

## Help

```bash
python transcriber.py -h
python batch_transcriber.py -h
```

---

**Example**: Transcribe a podcast episode
```bash
python transcriber.py episode.mp3 -o transcript.txt -m base -l en
```

Done! Check `transcript.txt` for the full transcription.
