"""Batch CLI transcriber for processing multiple local media files."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from transcriber import AudioTranscriber, SUPPORTED_OUTPUT_FORMATS, save_transcription


def batch_transcribe(
    directory: str | Path = ".",
    pattern: str = "*.mp3",
    output_dir: str | Path = "transcriptions",
    model_size: str = "base",
    output_format: str = "txt",
    language: str | None = None,
    device: str = "cpu",
) -> tuple[int, int]:
    """Transcribe all matching files in a directory, reusing a single loaded model."""
    target_dir = Path(directory)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    files = sorted(p for p in target_dir.glob(pattern) if p.is_file())
    if not files:
        print(f"No files found in '{target_dir}' matching '{pattern}'.")
        return 0, 0

    print(f"Found {len(files)} file(s) to transcribe.")
    transcriber = AudioTranscriber(model_size=model_size, language=language, device=device)

    completed = 0
    failed = 0
    for idx, file_path in enumerate(files, 1):
        print(f"\n[{idx}/{len(files)}] {file_path.name}")
        try:
            result = transcriber.transcribe(file_path)
            output_path = out_dir / f"{file_path.stem}.{output_format}"
            save_transcription(result, output_path, format=output_format)
            print(f"  -> Saved {output_path}")
            completed += 1
        except Exception as exc:
            print(f"  [ERROR] {exc}", file=sys.stderr)
            failed += 1

    print("\nBatch summary:")
    print(f"  Total:     {len(files)}")
    print(f"  Completed: {completed}")
    print(f"  Failed:    {failed}")
    print(f"  Output:    {out_dir.resolve()}")
    return completed, failed


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Batch transcribe local audio/video files.")
    parser.add_argument("pattern", nargs="?", default="*.mp3", help="Glob pattern (default: *.mp3)")
    parser.add_argument("-d", "--directory", default=".", help="Input directory (default: .)")
    parser.add_argument(
        "-o",
        "--output-dir",
        default="transcriptions",
        help="Output directory (default: transcriptions)",
    )
    parser.add_argument(
        "-m",
        "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Whisper model size (default: base)",
    )
    parser.add_argument(
        "-f",
        "--format",
        default="txt",
        choices=list(SUPPORTED_OUTPUT_FORMATS),
        help="Output format (default: txt)",
    )
    parser.add_argument("-l", "--language", help="ISO language code (auto-detect if omitted)")
    parser.add_argument(
        "--device",
        default="cpu",
        choices=["cpu", "cuda"],
        help="Inference device (default: cpu)",
    )
    return parser


def main() -> None:
    args = build_arg_parser().parse_args()
    _, failed = batch_transcribe(
        directory=args.directory,
        pattern=args.pattern,
        output_dir=args.output_dir,
        model_size=args.model,
        output_format=args.format,
        language=args.language,
        device=args.device,
    )
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
