"""
Comprehensive examples for using Transcriber Pro
CLI, GUI, and Python API usage
"""

# ============================================================================
# EXAMPLE 1: Command Line Interface (CLI)
# ============================================================================

"""
Basic usage:
    python transcriber.py audio.mp3
    python transcriber.py video.mp4 -o output.txt

Advanced usage:
    # Get subtitles from video
    python transcriber.py video.mp4 -o subs.srt -f srt
    
    # Use faster model
    python transcriber.py audio.mp3 -m tiny
    
    # Use better accuracy model
    python transcriber.py audio.mp3 -m medium -l en
    
    # Use GPU acceleration
    python transcriber.py audio.mp3 -d cuda
    
    # Batch process all MP3s
    python batch_transcriber.py '*.mp3'
"""


# ============================================================================
# EXAMPLE 2: GUI Applications
# ============================================================================

"""
Start the GUI:
    python launcher_gui.py          # Choose interface
    python transcriber_gui.py       # Tkinter GUI (recommended)
    python transcriber_gui_qt.py    # PyQt6 GUI (advanced)

Features:
    - Drag and drop files
    - Real-time preview
    - Multiple export formats
    - Progress tracking
    - Copy to clipboard
"""


# ============================================================================
# EXAMPLE 3: Python API - Basic Usage
# ============================================================================

from transcriber import AudioTranscriber

# Initialize transcriber
transcriber = AudioTranscriber(model_size='base', language='en')

# Transcribe a file
result = transcriber.transcribe('audio.mp3')

# Save in different formats
transcriber.save_transcription(result, 'output.txt', format='txt')
transcriber.save_transcription(result, 'output.json', format='json')
transcriber.save_transcription(result, 'output.srt', format='srt')
transcriber.save_transcription(result, 'output.vtt', format='vtt')

# Access the transcription text
print(result['text'])

# Access metadata
print(f"Language: {result['language']}")
print(f"Duration: {result['duration']} seconds")


# ============================================================================
# EXAMPLE 4: Python API - Advanced Usage with Segments
# ============================================================================

from transcriber import AudioTranscriber

transcriber = AudioTranscriber(model_size='small')
result = transcriber.transcribe('video.mp4')

# Get segments with timing information
for segment in result['segments']:
    start_time = segment['start']
    end_time = segment['end']
    text = segment['text']
    
    print(f"[{start_time:.2f}s - {end_time:.2f}s] {text}")


# ============================================================================
# EXAMPLE 5: Batch Processing in Python
# ============================================================================

from pathlib import Path
from transcriber import AudioTranscriber

# Initialize once to reuse model
transcriber = AudioTranscriber(model_size='base')

# Process all MP3 files in directory
audio_dir = Path('audio_files')
for audio_file in audio_dir.glob('*.mp3'):
    print(f"Processing: {audio_file.name}")
    
    result = transcriber.transcribe(audio_file)
    
    output_file = audio_dir / 'transcriptions' / (audio_file.stem + '.txt')
    output_file.parent.mkdir(exist_ok=True)
    
    transcriber.save_transcription(result, output_file, format='txt')
    
    print(f"Saved: {output_file}")


# ============================================================================
# EXAMPLE 6: Real-time Processing Callback
# ============================================================================

from transcriber import AudioTranscriber
import json

def process_transcription(file_path, callback=None):
    """
    Process a file and call callback with results.
    
    Args:
        file_path: Path to media file
        callback: Function to call with result
    """
    transcriber = AudioTranscriber(model_size='base')
    result = transcriber.transcribe(file_path)
    
    if callback:
        callback(result)
    
    return result

# Define callback function
def my_callback(result):
    print("Transcription complete!")
    print(f"Text length: {len(result['text'])} characters")
    print(f"First 100 chars: {result['text'][:100]}...")

# Use callback
process_transcription('audio.mp3', callback=my_callback)


# ============================================================================
# EXAMPLE 7: Error Handling
# ============================================================================

from transcriber import AudioTranscriber
from pathlib import Path

try:
    # Initialize
    transcriber = AudioTranscriber(model_size='base')
    
    # Check file exists
    audio_file = 'myaudio.mp3'
    if not Path(audio_file).exists():
        print(f"File not found: {audio_file}")
        exit(1)
    
    # Transcribe with error handling
    try:
        result = transcriber.transcribe(audio_file)
        transcriber.save_transcription(result, 'output.txt')
        print("Success!")
        
    except FileNotFoundError as e:
        print(f"File error: {e}")
    except ValueError as e:
        print(f"Format error: {e}")
    except RuntimeError as e:
        print(f"Transcription error: {e}")

except Exception as e:
    print(f"Unexpected error: {e}")


# ============================================================================
# EXAMPLE 8: Custom Processing Pipeline
# ============================================================================

from transcriber import AudioTranscriber
import json
from datetime import datetime

def transcribe_and_analyze(file_path):
    """
    Transcribe file and perform analysis.
    """
    transcriber = AudioTranscriber(model_size='small')
    
    # Transcribe
    result = transcriber.transcribe(file_path)
    text = result['text']
    
    # Analysis
    analysis = {
        'file': str(file_path),
        'timestamp': datetime.now().isoformat(),
        'language': result.get('language'),
        'duration': result.get('duration'),
        'word_count': len(text.split()),
        'character_count': len(text),
        'avg_chars_per_word': len(text) / len(text.split()) if text else 0,
        'text_preview': text[:200] + '...' if len(text) > 200 else text,
    }
    
    # Save analysis
    with open('analysis.json', 'w') as f:
        json.dump(analysis, f, indent=2)
    
    return analysis

result = transcribe_and_analyze('podcast.mp3')
print(result)


# ============================================================================
# EXAMPLE 9: GPU-Accelerated Batch Processing
# ============================================================================

from transcriber import AudioTranscriber
from pathlib import Path
import time

def batch_transcribe_gpu(directory, pattern='*.mp3'):
    """
    Batch transcribe using GPU acceleration.
    """
    files = list(Path(directory).glob(pattern))
    
    if not files:
        print("No files found")
        return
    
    # Initialize with GPU
    transcriber = AudioTranscriber(
        model_size='small',  # Medium for balance
        device='cuda'        # Use GPU
    )
    
    start_time = time.time()
    
    for i, file_path in enumerate(files, 1):
        print(f"[{i}/{len(files)}] {file_path.name}...", end=' ', flush=True)
        
        try:
            result = transcriber.transcribe(file_path)
            output_file = file_path.stem + '.txt'
            transcriber.save_transcription(result, output_file)
            print("OK")
        except Exception as e:
            print(f"ERROR: {e}")
    
    elapsed = time.time() - start_time
    print(f"\nProcessed {len(files)} files in {elapsed:.1f} seconds")

# Usage
batch_transcribe_gpu('audio_folder', '*.mp3')


# ============================================================================
# EXAMPLE 10: Integration with Web Service
# ============================================================================

"""
Example: Save transcription and serve via web

from flask import Flask, render_template
from transcriber import AudioTranscriber

app = Flask(__name__)
transcriber = AudioTranscriber()

@app.route('/transcribe/<filename>')
def transcribe(filename):
    try:
        result = transcriber.transcribe(filename)
        return {
            'status': 'success',
            'text': result['text'],
            'language': result['language'],
        }
    except Exception as e:
        return {'status': 'error', 'message': str(e)}, 400

if __name__ == '__main__':
    app.run(debug=True)
"""


# ============================================================================
# EXAMPLE 11: Command Line Tools
# ============================================================================

"""
Create command-line tool (save as transcribe.py):

import sys
import argparse
from transcriber import AudioTranscriber

def main():
    parser = argparse.ArgumentParser(description='Transcribe audio/video')
    parser.add_argument('file', help='Audio/video file')
    parser.add_argument('-o', '--output', help='Output file')
    parser.add_argument('-m', '--model', default='base', help='Model size')
    parser.add_argument('-l', '--language', help='Language code')
    
    args = parser.parse_args()
    
    transcriber = AudioTranscriber(model_size=args.model, language=args.language)
    result = transcriber.transcribe(args.file)
    
    output = args.output or args.file.replace(Path(args.file).suffix, '.txt')
    transcriber.save_transcription(result, output)
    
    print(f"Saved to: {output}")

if __name__ == '__main__':
    main()

# Usage:
#   python transcribe.py audio.mp3
#   python transcribe.py video.mp4 -o output.txt -m small -l en
"""


# ============================================================================
# EXAMPLE 12: Supported Languages
# ============================================================================

"""
Language codes for -l flag:

Common languages:
    en   - English
    es   - Spanish
    fr   - French
    de   - German
    it   - Italian
    pt   - Portuguese
    ru   - Russian
    zh   - Chinese (Mandarin)
    ja   - Japanese
    ko   - Korean
    ar   - Arabic
    hi   - Hindi
    tr   - Turkish
    pl   - Polish
    th   - Thai
    vi   - Vietnamese
    id   - Indonesian
    fil  - Filipino
    nl   - Dutch

Full list: 99+ languages supported
See: https://github.com/openai/whisper/blob/main/whisper/tokenizer.py
"""


# ============================================================================
# EXAMPLE 13: Model Selection Guide
# ============================================================================

"""
Model size comparison:

tiny   - 39 MB   - Fastest, OK accuracy
base   - 140 MB  - Good balance (recommended)
small  - 244 MB  - Better accuracy
medium - 769 MB  - Very good accuracy
large  - 1.5 GB  - Best accuracy

Typical processing times (60-second audio):
tiny   - 5-10 seconds
base   - 10-20 seconds
small  - 20-40 seconds
medium - 1-2 minutes
large  - 3-5 minutes

(Times vary based on hardware)
"""


# ============================================================================
# OUTPUT FORMATS
# ============================================================================

"""
TXT Format:
    Plain text transcription only

JSON Format:
    {
        "text": "Full transcription...",
        "segments": [
            {
                "start": 0.0,
                "end": 3.2,
                "text": "First segment..."
            }
        ],
        "language": "en",
        "duration": 60.5
    }

VTT Format (WebVTT):
    WEBVTT
    
    00:00:00.000 --> 00:00:03.200
    First segment text here
    
    00:00:03.200 --> 00:00:06.500
    Next segment text

SRT Format (SubRip):
    1
    00:00:00,000 --> 00:00:03,200
    First segment text here
    
    2
    00:00:03,200 --> 00:00:06,500
    Next segment text
"""


print(__doc__)
