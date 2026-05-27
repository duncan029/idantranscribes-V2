"""
Benchmark script for downloader, extraction, and transcription optimizations.
Usage:
    python benchmark_optimizations.py --url <test_url>
    python benchmark_optimizations.py --file <local_video_or_audio>

Measures and prints timings for download, extraction, and transcription, and verifies file integrity using SHA-256.
"""
import argparse
import hashlib
import time
import os
import json
from pathlib import Path

from transcriber import AudioTranscriber


def load_hf_token():
    """Load HF_TOKEN from config, environment, or None."""
    # Check saved config first
    app_name = "idanTranscribes"
    base_dir = Path(os.getenv("APPDATA", str(Path.home())))
    config_path = base_dir / app_name / "config.json"
    
    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            token = config.get("hf_token", "").strip()
            if token:
                print(f"Loaded HF_TOKEN from config.")
                os.environ["HF_TOKEN"] = token
                return token
        except Exception:
            pass
    
    # Check environment variables
    token = (
        os.getenv("HF_TOKEN")
        or os.getenv("HUGGINGFACE_TOKEN")
        or ""
    ).strip()
    if token:
        print(f"Using HF_TOKEN from environment.")
        return token
    
    return None


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def timed(func, *args, **kwargs):
    t0 = time.time()
    r = func(*args, **kwargs)
    t1 = time.time()
    return (t1 - t0), r


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="URL to download and transcribe (audio/video)")
    group.add_argument("--file", help="Local audio/video file to transcribe")
    parser.add_argument("--model", default="base", help="Whisper model size (default: base)")
    parser.add_argument("--device", default="cpu", help="Device: cpu or cuda")
    parser.add_argument("--include-speakers", action="store_true")
    parser.add_argument("--hf-token", default=None, help="Hugging Face token for diarization (if needed)")
    args = parser.parse_args()

    # Load HF token from config or environment
    token = load_hf_token()
    if args.hf_token:
        os.environ["HF_TOKEN"] = args.hf_token
        print(f"Using HF_TOKEN from --hf-token argument.")

    transcriber = AudioTranscriber(model_size=args.model, device=args.device)

    if args.url:
        print("Downloading from URL and extracting audio...")
        download_time, result = timed(transcriber._download_audio_from_url, args.url)
        audio_file, temp_dir = result
        print(f"Download+postprocess time: {download_time:.2f}s -> {audio_file}")
        print(f"SHA256: {sha256(audio_file)}")
        extract_time = 0.0
    else:
        audio_file = args.file
        # If input is video, extract audio
        p = Path(audio_file)
        if p.suffix.lower() in transcriber.VIDEO_FORMATS:
            print("Extracting audio from local video...")
            extract_time, audio_file = timed(transcriber.extract_audio_from_video, audio_file)
            print(f"Extraction time: {extract_time:.2f}s -> {audio_file}")
            print(f"SHA256: {sha256(audio_file)}")

    print("Running transcription...")
    trans_time, result = timed(transcriber.transcribe, audio_file, include_speakers=args.include_speakers, hf_token=args.hf_token)
    print(f"Transcription time: {trans_time:.2f}s")
    print(f"Transcribed language: {result.get('language')}")
    total_text = result.get('text','')
    print(f"Text length: {len(total_text)} characters")

    # Clean up any temporary dirs if applicable
    try:
        if args.url:
            import shutil
            shutil.rmtree(temp_dir, ignore_errors=True)
    except Exception:
        pass

    print("Benchmark complete.")


if __name__ == '__main__':
    main()
