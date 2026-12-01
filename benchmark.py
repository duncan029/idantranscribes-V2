"""Benchmark script for URL download, video audio extraction, and transcription stages."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

from transcriber import AudioTranscriber


def load_hf_token() -> str | None:
    """Resolve an optional Hugging Face token from local config or environment."""
    base_dir = Path(os.getenv("APPDATA", str(Path.home())))
    config_path = base_dir / "idanTranscribes" / "config.json"

    if config_path.exists():
        try:
            config = json.loads(config_path.read_text(encoding="utf-8"))
            token = str(config.get("hf_token", "")).strip()
            if token:
                return token
        except Exception:
            pass

    token = (os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN") or "").strip()
    return token or None


def sha256(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def timed(func, *args, **kwargs):
    start = time.time()
    result = func(*args, **kwargs)
    return (time.time() - start), result


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark idanTranscribes pipeline stages.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", help="Media URL to download and transcribe")
    group.add_argument("--file", help="Local audio/video file to transcribe")
    parser.add_argument("--model", default="base", help="Whisper model size (default: base)")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--include-speakers", action="store_true")
    parser.add_argument("--hf-token", default=None, help="Hugging Face token for diarization")
    args = parser.parse_args()

    token = (args.hf_token or load_hf_token() or "").strip() or None
    transcriber = AudioTranscriber(model_size=args.model, device=args.device)

    cleanup_dirs: list[Path] = []
    try:
        if args.url:
            download_time, (audio_file, temp_dir) = timed(transcriber._download_audio_from_url, args.url)
            cleanup_dirs.append(temp_dir)
            print(f"Download + WAV conversion: {download_time:.2f}s -> {audio_file}")
            print(f"SHA-256: {sha256(audio_file)}")
        else:
            source_path = Path(args.file)
            if transcriber.is_video_file(source_path):
                extract_time, (audio_file, temp_dir) = timed(
                    transcriber.extract_audio_from_video, source_path
                )
                if temp_dir:
                    cleanup_dirs.append(temp_dir)
                print(f"Audio extraction: {extract_time:.2f}s -> {audio_file}")
                print(f"SHA-256: {sha256(audio_file)}")
            else:
                audio_file = source_path

        trans_time, result = timed(
            transcriber.transcribe,
            audio_file,
            include_speakers=args.include_speakers,
            hf_token=token,
        )
        print(f"Transcription: {trans_time:.2f}s")
        print(f"Language: {result.get('language')} | Characters: {len(result.get('text', ''))}")
    finally:
        for directory in cleanup_dirs:
            shutil.rmtree(directory, ignore_errors=True)


if __name__ == "__main__":
    main()
