# Video/Audio to Text Transcriber

A powerful Python application to transcribe audio and video files to text using OpenAI's Whisper model.

## Features

- ✅ **Audio Support**: MP3, WAV, M4A, FLAC, OGG, WMA
- ✅ **Video Support**: MP4, AVI, MOV, MKV, FLV, WMV, WEBM
- ✅ **Multiple Output Formats**: Plain text, JSON, VTT (with timestamps), SRT (subtitles)
- ✅ **Language Detection**: Auto-detect or specify language
- ✅ **Multiple Model Sizes**: Tiny, Base, Small, Medium, Large (accuracy vs speed)
- ✅ **GPU Support**: Use CUDA for faster processing
- ✅ **Batch Processing**: Easily adaptable for multiple files

## Installation

### Requirements
- Python 3.8+
- FFmpeg (required by whisper)

### Windows Setup

1. **Install FFmpeg**:
   ```bash
   # Using Chocolatey
   choco install ffmpeg
   
   # Or download from: https://ffmpeg.org/download.html
   ```

2. **Install Python packages**:
   ```bash
   pip install -r requirements.txt
   ```

### macOS Setup

```bash
# Install FFmpeg
brew install ffmpeg

# Install Python packages
pip install -r requirements.txt
```

### Linux Setup

```bash
# Ubuntu/Debian
sudo apt-get install ffmpeg
pip install -r requirements.txt

# Fedora
sudo dnf install ffmpeg
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
# Transcribe audio file
python transcriber.py audio.mp3

# Transcribe video file
python transcriber.py video.mp4
```

### Advanced Options

```bash
# Specify output file and format
python transcriber.py audio.mp3 -o my_transcript.txt
python transcriber.py audio.mp3 -o transcript.json -f json
python transcriber.py audio.mp3 -o subtitles.srt -f srt

# Use specific language (faster, more accurate if known)
python transcriber.py audio.mp3 -l en

# Use smaller/larger model
python transcriber.py audio.mp3 -m tiny      # Fast, less accurate
python transcriber.py audio.mp3 -m small     # Balanced
python transcriber.py audio.mp3 -m large     # Slow, most accurate

# Use GPU acceleration
python transcriber.py audio.mp3 -d cuda

# Combine options
python transcriber.py video.mp4 -o transcript.vtt -f vtt -m small -l en
```

### Output Formats

- **txt**: Plain text transcription
- **json**: Full JSON with metadata and segments
- **vtt**: WebVTT format with timestamps (for subtitles)
- **srt**: SubRip format (standard subtitle format)

## Model Sizes

| Model | Size | Speed | Accuracy | VRAM |
|-------|------|-------|----------|------|
| tiny  | 39M  | Fastest | Lower | 1GB |
| base  | 140M | Fast | Good | 1GB |
| small | 244M | Medium | Better | 2GB |
| medium | 769M | Slow | Very Good | 5GB |
| large | 1.5B | Slowest | Best | 10GB |

**Recommendation**: Start with `base` for general use. Use `tiny` for quick processing, `small`/`medium` for better accuracy.

## Examples

### Example 1: Quick Transcription
```bash
python transcriber.py myaudio.mp3
# Output: myaudio.txt
```

### Example 2: Get Subtitles from Video
```bash
python transcriber.py movie.mp4 -o movie_subtitles.srt -f srt -m small
# Output: movie_subtitles.srt
```

### Example 3: Detailed Analysis
```bash
python transcriber.py interview.mp3 -o interview_data.json -f json -m medium
# Output: interview_data.json (includes timing, confidence, segments)
```

### Example 4: Batch Processing
Create `batch_transcribe.py`:
```python
from pathlib import Path
from transcriber import AudioTranscriber

transcriber = AudioTranscriber(model_size='base')

for audio_file in Path('.').glob('*.mp3'):
    result = transcriber.transcribe(audio_file)
    transcriber.save_transcription(result, audio_file.stem + '.txt')
```

Then run:
```bash
python batch_transcribe.py
```

## Python API Usage

```python
from transcriber import AudioTranscriber

# Initialize
transcriber = AudioTranscriber(model_size='base', language='en')

# Transcribe
result = transcriber.transcribe('audio.mp3')

# Save in different formats
transcriber.save_transcription(result, 'output.txt', format='txt')
transcriber.save_transcription(result, 'output.json', format='json')
transcriber.save_transcription(result, 'output.vtt', format='vtt')

# Access transcription text
print(result['text'])

# Access segments with timing
for segment in result['segments']:
    print(f"{segment['start']:.2f}s - {segment['end']:.2f}s: {segment['text']}")
```

## Troubleshooting

### "FFmpeg not found"
- Install FFmpeg (see Installation section)
- Add FFmpeg to PATH

### "CUDA out of memory"
- Use smaller model: `-m base` instead of `-m large`
- Use CPU: `-d cpu`
- Close other applications

### "moviepy not installed"
- Install with: `pip install moviepy`
- If issues persist, use `pip install moviepy imageio imageio-ffmpeg`

### Slow processing
- Use smaller model: `-m tiny` or `-m base`
- Reduce audio quality beforehand
- Use GPU: `-d cuda` (if available)

### Poor transcription quality
- Use larger model: `-m medium` or `-m large`
- Specify language with `-l` flag
- Improve audio quality (reduce background noise)

## Performance Tips

1. **For real-time applications**: Use `tiny` or `base` model
2. **For accuracy**: Use `medium` or `large` model
3. **For batch processing**: Process multiple files with smaller models
4. **Pre-process audio**: Reduce noise and normalize volume
5. **GPU usage**: Install CUDA for 5-10x speedup

## Supported Languages

Whisper supports 99+ languages. Specify with language code:
- `en` - English
- `es` - Spanish
- `fr` - French
- `de` - German
- `zh` - Chinese (Mandarin)
- `ja` - Japanese
- `ko` - Korean
- [See full list](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py)

## License

This project uses OpenAI's Whisper model (MIT License).

## Resources

- [Whisper Documentation](https://github.com/openai/whisper)
- [FFmpeg Installation](https://ffmpeg.org/download.html)
- [Language Codes](https://en.wikipedia.org/wiki/List_of_ISO_639-1_codes)
