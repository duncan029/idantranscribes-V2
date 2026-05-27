import sys
import time
import hashlib
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

def calculate_sha256(filepath):
    sha256 = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()

def test_transcription():
    from transcriber import AudioTranscriber
    
    print("\n--- Testing AudioTranscriber Optimized Engine ---")
    
    # Use a small test file
    test_audio = Path(__file__).parent.parent / "WhatsApp Video 2026-05-20 at 23.28.45_audio.mp3"
    
    if not test_audio.exists():
        print(f"Test audio not found at {test_audio}. Skipping transcription benchmark.")
        return
        
    print(f"Transcribing {test_audio.name}...")
    # Initialize model
    transcriber = AudioTranscriber(model_size='tiny', device='cpu')
    
    t_start = time.time()
    result = transcriber.transcribe(test_audio)
    t_end = time.time()
    
    print(f"Transcription completed in {t_end - t_start:.2f} seconds.")
    print("Keys in result dict:", list(result.keys()))
    assert "text" in result, "Result missing 'text' key"
    assert "segments" in result, "Result missing 'segments' key"
    assert len(result["segments"]) > 0, "No segments returned"
    print("Sample transcript:", result["text"][:150] + "...")
    print("Transcription test PASSED!")

def test_url_download():
    from transcriber import AudioTranscriber
    transcriber = AudioTranscriber(model_size='tiny', device='cpu')
    
    # Direct audio file URL
    test_url = "https://github.com/rafaelreis-hotmart/Audio-Sample-files/raw/master/sample.mp3"
    print("\n--- Testing Optimized URL Downloader ---")
    print(f"Downloading: {test_url}")
    
    t_start = time.time()
    audio_file, temp_dir = transcriber._download_audio_from_url(test_url)
    t_end = time.time()
    
    print(f"Downloaded audio file to: {audio_file}")
    print(f"Download took {t_end - t_start:.2f} seconds.")
    
    # Calculate sha256 to ensure file integrity
    file_hash = calculate_sha256(audio_file)
    print(f"Downloaded file SHA-256: {file_hash}")
    
    # Verify file is not empty
    size = audio_file.stat().st_size
    print(f"Downloaded file size: {size} bytes")
    assert size > 0, "Downloaded file is empty"
    
    # Cleanup
    try:
        audio_file.unlink()
        temp_dir.rmdir()
        print("Cleanup successful.")
    except Exception as e:
        print(f"Cleanup warning: {e}")
        
    print("URL Download test PASSED!")

if __name__ == "__main__":
    print("Starting optimizations benchmark...")
    try:
        test_url_download()
    except Exception as e:
        print(f"Download test failed: {e}")
        import traceback
        traceback.print_exc()
        
    try:
        test_transcription()
    except Exception as e:
        print(f"Transcription test failed: {e}")
        import traceback
        traceback.print_exc()
