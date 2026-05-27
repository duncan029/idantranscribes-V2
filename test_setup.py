"""
Test script to verify transcriber setup and create sample usage.
"""

from transcriber import AudioTranscriber
import os

print("\n" + "="*60)
print("TRANSCRIBER SETUP TEST")
print("="*60)

try:
    # Test initialization
    print("\n1. Loading Whisper model...")
    transcriber = AudioTranscriber(model_size='base')
    print("   [OK] Model loaded successfully!")
    
    # Show usage info
    print("\n2. Ready to transcribe!")
    print("\n   Usage examples:")
    print("   - python transcriber.py audio.mp3")
    print("   - python transcriber.py video.mp4 -o output.txt")
    print("   - python transcriber.py audio.wav -f json -o output.json")
    print("   - python transcriber.py audio.mp3 -m tiny -d cuda")
    
    print("\n3. Supported formats:")
    print(f"   Audio: {', '.join(transcriber.AUDIO_FORMATS)}")
    print(f"   Video: {', '.join(transcriber.VIDEO_FORMATS)}")
    
    print("\n[SUCCESS] Transcriber is ready to use!")
    print("\n" + "="*60)
    
except Exception as e:
    print(f"\n[ERROR] Error: {e}")
    print("Please check your installation.")
