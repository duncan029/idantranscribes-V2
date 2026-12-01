"""Core audio, video, and web URL transcription engine built on faster-whisper."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import urlparse

_DLL_DIR_HANDLES: list = []


def _register_windows_dll_dirs() -> None:
    """Expose bundled MSVC runtime DLLs (e.g. from PyQt6) on Windows if present."""
    if os.name != "nt" or not hasattr(os, "add_dll_directory"):
        return
    spec = importlib.util.find_spec("PyQt6")
    if spec and spec.origin:
        qt_bin = Path(spec.origin).resolve().parent / "Qt6" / "bin"
        if qt_bin.is_dir():
            try:
                _DLL_DIR_HANDLES.append(os.add_dll_directory(str(qt_bin)))
            except OSError:
                pass


_register_windows_dll_dirs()

try:
    from faster_whisper import WhisperModel
except ImportError as exc:  # pragma: no cover - handled at initialization
    WhisperModel = None
    _WHISPER_IMPORT_ERROR = exc
else:
    _WHISPER_IMPORT_ERROR = None

try:
    import psutil
except ImportError:
    psutil = None

try:
    import torchaudio
except ImportError:
    torchaudio = None

try:
    import yt_dlp
except ImportError:
    yt_dlp = None


AUDIO_FORMATS = {".mp3", ".wav", ".m4a", ".flac", ".ogg", ".wma"}
VIDEO_FORMATS = {".mp4", ".avi", ".mov", ".mkv", ".flv", ".wmv", ".webm"}
SUPPORTED_OUTPUT_FORMATS = ("txt", "json", "vtt", "srt")
DIARIZATION_MODELS = (
    "pyannote/speaker-diarization-community-1",
    "pyannote/speaker-diarization-3.1",
)


def format_timestamp(seconds: float, srt: bool = False) -> str:
    """Convert a timestamp in seconds to WebVTT or SRT format."""
    total_millis = max(0, int(round(float(seconds) * 1000)))
    total_seconds, millis = divmod(total_millis, 1000)
    hours, remainder = divmod(total_seconds, 3600)
    minutes, secs = divmod(remainder, 60)
    separator = "," if srt else "."
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{separator}{millis:03d}"


def format_transcription_text(
    result: dict,
    include_timestamps: bool = False,
    include_speakers: bool = False,
) -> str:
    """Render transcript text with optional timestamps and speaker labels."""
    segments = result.get("segments") or []
    if not segments or (not include_timestamps and not include_speakers):
        return result.get("text", "")

    lines = []
    for segment in segments:
        text = str(segment.get("text", "")).strip()
        if not text:
            continue

        parts = []
        if include_timestamps:
            start = format_timestamp(segment.get("start", 0.0))
            end = format_timestamp(segment.get("end", 0.0))
            parts.append(f"[{start} - {end}]")

        if include_speakers and segment.get("speaker"):
            parts.append(f"{segment['speaker']}:")

        parts.append(text)
        lines.append(" ".join(parts))

    return "\n".join(lines) if lines else result.get("text", "")


def save_transcription(
    result: dict,
    output_path: str | Path,
    format: str = "txt",
    include_timestamps: bool = False,
    include_speakers: bool = False,
) -> Path:
    """Write a transcription result dictionary to disk without loading a model."""
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fmt = format.lower()

    if fmt == "txt":
        content = format_transcription_text(
            result,
            include_timestamps=include_timestamps,
            include_speakers=include_speakers,
        )
        target.write_text(content, encoding="utf-8")
    elif fmt == "json":
        target.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    elif fmt == "vtt":
        lines = ["WEBVTT", ""]
        for segment in result.get("segments", []):
            start = format_timestamp(segment.get("start", 0.0), srt=False)
            end = format_timestamp(segment.get("end", 0.0), srt=False)
            text = str(segment.get("text", "")).strip()
            if include_speakers and segment.get("speaker"):
                text = f"{segment['speaker']}: {text}"
            lines.extend([f"{start} --> {end}", text, ""])
        target.write_text("\n".join(lines), encoding="utf-8")
    elif fmt == "srt":
        lines = []
        for idx, segment in enumerate(result.get("segments", []), 1):
            start = format_timestamp(segment.get("start", 0.0), srt=True)
            end = format_timestamp(segment.get("end", 0.0), srt=True)
            text = str(segment.get("text", "")).strip()
            if include_speakers and segment.get("speaker"):
                text = f"{segment['speaker']}: {text}"
            lines.extend([str(idx), f"{start} --> {end}", text, ""])
        target.write_text("\n".join(lines), encoding="utf-8")
    else:
        raise ValueError(
            f"Unsupported format '{format}'. Expected one of: {', '.join(SUPPORTED_OUTPUT_FORMATS)}"
        )

    return target


class AudioTranscriber:
    """Handles audio extraction, URL downloading, transcription, and optional diarization."""

    DIARIZATION_MODELS = DIARIZATION_MODELS
    AUDIO_FORMATS = AUDIO_FORMATS
    VIDEO_FORMATS = VIDEO_FORMATS

    def __init__(self, model_size: str = "base", language: str | None = None, device: str = "cpu"):
        if WhisperModel is None:
            raise RuntimeError(
                "faster-whisper is not installed. Install dependencies with: pip install -r requirements.txt"
            ) from _WHISPER_IMPORT_ERROR

        self.model_size = model_size
        self.language = language
        self.device = device
        self.physical_cores = (psutil.cpu_count(logical=False) if psutil else None) or 4
        self.compute_type = "float16" if device == "cuda" else "int8"

        self._emit_status(
            f"Loading Whisper model '{model_size}' on {device} ({self.compute_type})..."
        )
        self.model = WhisperModel(
            model_size,
            device=device,
            compute_type=self.compute_type,
            cpu_threads=self.physical_cores,
        )

    @staticmethod
    def _emit_status(message: str) -> None:
        print(f"STATUS: {message}", file=sys.stderr, flush=True)

    @staticmethod
    def _emit_progress(progress_callback, progress: int | float) -> None:
        if progress_callback is None:
            return
        try:
            progress_callback(max(0, min(100, int(progress))))
        except Exception:
            pass

    @staticmethod
    def _resolve_tool_path(tool_name: str) -> str:
        """Locate a bundled binary first, then fall back to the system PATH."""
        candidates = []
        if getattr(sys, "frozen", False):
            executable_dir = Path(sys.executable).resolve().parent
            candidates.append(executable_dir / tool_name)
            candidates.append(Path(getattr(sys, "_MEIPASS", executable_dir)) / tool_name)
        else:
            candidates.append(Path(__file__).resolve().parent / tool_name)

        for candidate in candidates:
            if candidate.exists():
                return str(candidate)

        resolved = shutil.which(tool_name)
        if resolved:
            return resolved

        raise FileNotFoundError(
            f"Required binary '{tool_name}' was not found on PATH or next to the application."
        )

    @classmethod
    def _resolve_ffmpeg_binary(cls) -> str:
        return cls._resolve_tool_path("ffmpeg.exe" if os.name == "nt" else "ffmpeg")

    def is_audio_file(self, file_path: str | Path) -> bool:
        return Path(file_path).suffix.lower() in self.AUDIO_FORMATS

    def is_video_file(self, file_path: str | Path) -> bool:
        return Path(file_path).suffix.lower() in self.VIDEO_FORMATS

    @staticmethod
    def is_youtube_url(source: str) -> bool:
        parsed = urlparse(str(source).strip())
        host = parsed.netloc.lower()
        return bool(host) and (
            host == "youtu.be"
            or host.endswith(".youtu.be")
            or host == "youtube.com"
            or host.endswith(".youtube.com")
        )

    @staticmethod
    def is_web_url(source: str) -> bool:
        parsed = urlparse(str(source).strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)

    def _download_audio_from_url(self, url: str) -> tuple[Path, Path]:
        """Download audio from a supported media URL into a temporary 16 kHz mono WAV."""
        if yt_dlp is None:
            raise RuntimeError("URL transcription requires yt-dlp. Install with: pip install yt-dlp")

        temp_dir = Path(tempfile.mkdtemp(prefix="idantranscribes_web_"))
        ffmpeg_dir = str(Path(self._resolve_ffmpeg_binary()).parent)

        ydl_opts = {
            "format": "bestaudio[abr<=96]/bestaudio",
            "outtmpl": str(temp_dir / "%(id)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "concurrent_fragment_downloads": 5,
            "ffmpeg_location": ffmpeg_dir,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "wav",
                }
            ],
            "postprocessor_args": ["-ar", "16000", "-ac", "1", "-c:a", "pcm_s16le"],
        }

        if shutil.which("aria2c"):
            ydl_opts["external_downloader"] = "aria2c"
            ydl_opts["external_downloader_args"] = ["-x", "8", "-s", "8"]

        self._emit_status("Downloading audio from URL...")
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                expected = Path(ydl.prepare_filename(info)).with_suffix(".wav")
                if expected.exists():
                    return expected, temp_dir

            candidates = [p for p in temp_dir.iterdir() if p.is_file() and p.suffix.lower() == ".wav"]
            if not candidates:
                candidates = [
                    p
                    for p in temp_dir.iterdir()
                    if p.is_file() and p.suffix.lower() in self.AUDIO_FORMATS.union({".wav"})
                ]
            if not candidates:
                raise RuntimeError("Audio download finished, but no audio file was produced.")
            return max(candidates, key=lambda path: path.stat().st_mtime), temp_dir
        except Exception:
            shutil.rmtree(temp_dir, ignore_errors=True)
            raise

    def extract_audio_from_video(
        self,
        video_path: str | Path,
        output_audio_path: str | Path | None = None,
    ) -> tuple[Path, Path | None]:
        """Extract 16 kHz mono WAV audio from a video file using ffmpeg."""
        temp_dir: Path | None = None
        if output_audio_path is None:
            temp_dir = Path(tempfile.mkdtemp(prefix="idantranscribes_vid_"))
            output_path = temp_dir / f"{Path(video_path).stem}.wav"
        else:
            output_path = Path(output_audio_path)

        self._emit_status("Extracting audio from video...")
        try:
            ffmpeg_binary = self._resolve_ffmpeg_binary()
            cmd = [
                ffmpeg_binary,
                "-i",
                str(video_path),
                "-ar",
                "16000",
                "-ac",
                "1",
                "-c:a",
                "pcm_s16le",
                "-y",
                str(output_path),
            ]
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            return output_path, temp_dir
        except subprocess.CalledProcessError as exc:
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            detail = (exc.stderr or "").strip() or str(exc)
            raise RuntimeError(f"FFmpeg audio extraction failed: {detail}") from exc
        except Exception:
            if temp_dir:
                shutil.rmtree(temp_dir, ignore_errors=True)
            raise

    def transcribe(
        self,
        file_path: str | Path,
        include_speakers: bool = False,
        hf_token: str | None = None,
        progress_callback=None,
    ) -> dict:
        """Transcribe a local audio/video file or media URL."""
        source = str(file_path).strip()
        cleanup_paths: list[Path] = []
        is_url = self.is_web_url(source)

        try:
            if is_url:
                audio_file, temp_dir = self._download_audio_from_url(source)
                cleanup_paths.append(temp_dir)
                display_source = source
            else:
                local_path = Path(source)
                if not local_path.exists():
                    raise FileNotFoundError(f"File not found: {local_path}")

                if self.is_video_file(local_path):
                    audio_file, temp_dir = self.extract_audio_from_video(local_path)
                    if temp_dir:
                        cleanup_paths.append(temp_dir)
                    else:
                        cleanup_paths.append(audio_file)
                elif self.is_audio_file(local_path):
                    audio_file = local_path
                else:
                    raise ValueError(
                        f"Unsupported file format '{local_path.suffix}'. "
                        f"Audio: {', '.join(sorted(self.AUDIO_FORMATS))}; "
                        f"Video: {', '.join(sorted(self.VIDEO_FORMATS))}"
                    )
                display_source = str(local_path)

            self._emit_status(f"Transcribing {Path(display_source).name if not is_url else 'stream'}...")
            segments, info = self.model.transcribe(
                str(audio_file),
                language=self.language,
                beam_size=5,
            )

            total_duration = float(getattr(info, "duration", 0.0) or 0.0)
            max_progress = 85 if include_speakers else 100
            segments_list = []
            full_text = []
            last_progress = 0

            for segment in segments:
                segments_list.append(
                    {
                        "start": float(segment.start),
                        "end": float(segment.end),
                        "text": segment.text,
                    }
                )
                full_text.append(segment.text)

                if total_duration > 0:
                    current_progress = int((float(segment.end) / total_duration) * max_progress)
                else:
                    current_progress = max_progress

                current_progress = max(last_progress, min(max_progress, current_progress))
                last_progress = current_progress
                self._emit_progress(progress_callback, current_progress)

            result = {
                "text": "".join(full_text).strip(),
                "segments": segments_list,
                "language": getattr(info, "language", self.language),
                "duration": total_duration,
                "source": display_source,
                "transcribed_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            }

            if not segments_list:
                self._emit_progress(progress_callback, max_progress)

            if include_speakers:
                result = self._apply_speaker_diarization(
                    audio_file,
                    result,
                    hf_token=hf_token,
                    progress_callback=progress_callback,
                )
            else:
                self._emit_progress(progress_callback, 100)
                self._emit_status("Transcription complete.")

            return result
        finally:
            for path in cleanup_paths:
                try:
                    if path.is_dir():
                        shutil.rmtree(path, ignore_errors=True)
                    elif path.exists():
                        path.unlink(missing_ok=True)
                except Exception:
                    pass

    def _apply_speaker_diarization(
        self,
        audio_file: Path,
        result: dict,
        hf_token: str | None = None,
        progress_callback=None,
    ) -> dict:
        """Annotate transcript segments with speaker labels via pyannote.audio."""
        try:
            from pyannote.audio import Pipeline
        except ImportError as exc:
            raise RuntimeError(
                "Speaker diarization requires pyannote.audio. "
                "Install optional extras with: pip install -r requirements-diarization.txt"
            ) from exc

        token = (hf_token or os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN") or "").strip()
        if not token:
            raise RuntimeError(
                "Speaker diarization requires a Hugging Face token (HF_TOKEN or HUGGINGFACE_TOKEN)."
            )

        pipeline = None
        last_error = None
        for model_id in self.DIARIZATION_MODELS:
            self._emit_status(f"Loading diarization model ({model_id})...")
            try:
                try:
                    pipeline = Pipeline.from_pretrained(model_id, token=token)
                except TypeError:
                    pipeline = Pipeline.from_pretrained(model_id, use_auth_token=token)
                break
            except Exception as exc:
                last_error = exc
                message = str(exc).lower()
                if any(term in message for term in ("403", "gated repo", "authorized list", "restricted")):
                    continue
                raise

        if pipeline is None:
            raise RuntimeError(
                "Speaker diarization access was denied on Hugging Face. Accept the license terms for "
                "pyannote/speaker-diarization-community-1 or pyannote/speaker-diarization-3.1."
            ) from last_error

        self._emit_status("Preparing audio for speaker diarization...")
        self._emit_progress(progress_callback, 90)
        diarization_audio, temp_wav_path = self._prepare_diarization_audio(audio_file)
        try:
            self._emit_status("Running speaker diarization...")
            self._emit_progress(progress_callback, 95)
            diarization = pipeline(diarization_audio)
        finally:
            try:
                Path(temp_wav_path).unlink(missing_ok=True)
            except Exception:
                pass

        speaker_turns = []
        speaker_annotation = getattr(diarization, "speaker_diarization", None)
        if speaker_annotation is None:
            speaker_annotation = getattr(diarization, "exclusive_speaker_diarization", None)
        if speaker_annotation is None:
            speaker_annotation = diarization

        if hasattr(speaker_annotation, "itertracks"):
            for turn, _, speaker in speaker_annotation.itertracks(yield_label=True):
                speaker_turns.append((float(turn.start), float(turn.end), str(speaker)))
        else:
            for turn, speaker in speaker_annotation:
                speaker_turns.append((float(turn.start), float(turn.end), str(speaker)))

        for segment in result.get("segments", []):
            segment["speaker"] = self._assign_speaker_label(
                float(segment.get("start", 0.0)),
                float(segment.get("end", 0.0)),
                speaker_turns,
            )

        result["speaker_diarization"] = True
        self._emit_progress(progress_callback, 100)
        self._emit_status("Transcription complete.")
        return result

    def _prepare_diarization_audio(self, audio_file: Path) -> tuple[dict, str]:
        """Convert audio to 16 kHz mono WAV and load waveform tensor for pyannote."""
        if torchaudio is None:
            raise RuntimeError("Speaker diarization requires torchaudio to be installed.")

        temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        temp_wav.close()

        try:
            cmd = [
                self._resolve_ffmpeg_binary(),
                "-y",
                "-i",
                str(audio_file),
                "-ac",
                "1",
                "-ar",
                "16000",
                temp_wav.name,
            ]
            subprocess.run(cmd, capture_output=True, text=True, check=True)
            waveform, sample_rate = torchaudio.load(temp_wav.name)
            return {"waveform": waveform, "sample_rate": sample_rate}, temp_wav.name
        except subprocess.CalledProcessError as exc:
            Path(temp_wav.name).unlink(missing_ok=True)
            detail = (exc.stderr or "").strip() or str(exc)
            raise RuntimeError(f"FFmpeg diarization prep failed: {detail}") from exc
        except Exception:
            Path(temp_wav.name).unlink(missing_ok=True)
            raise

    @staticmethod
    def _assign_speaker_label(
        start: float,
        end: float,
        speaker_turns: list[tuple[float, float, str]],
    ) -> str:
        """Assign the speaker label with the largest temporal overlap for a segment."""
        overlaps: dict[str, float] = {}
        for turn_start, turn_end, speaker in speaker_turns:
            overlap = max(0.0, min(end, turn_end) - max(start, turn_start))
            if overlap > 0:
                overlaps[speaker] = overlaps.get(speaker, 0.0) + overlap

        if not overlaps:
            return "SPEAKER_UNKNOWN"
        return max(overlaps, key=overlaps.get)

    @staticmethod
    def save_transcription(
        result: dict,
        output_path: str | Path,
        format: str = "txt",
        include_timestamps: bool = False,
        include_speakers: bool = False,
    ) -> Path:
        return save_transcription(
            result,
            output_path,
            format=format,
            include_timestamps=include_timestamps,
            include_speakers=include_speakers,
        )

    @staticmethod
    def _format_timestamp(seconds: float, srt: bool = False) -> str:
        return format_timestamp(seconds, srt=srt)


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Transcribe local audio/video files or web media URLs to text or subtitles.",
    )
    parser.add_argument("input", help="Local audio/video path or http(s) media URL")
    parser.add_argument("-o", "--output", help="Output file path (default: <input_stem>.<format>)")
    parser.add_argument(
        "-f",
        "--format",
        choices=list(SUPPORTED_OUTPUT_FORMATS),
        default="txt",
        help="Output format (default: txt)",
    )
    parser.add_argument(
        "-m",
        "--model",
        choices=["tiny", "base", "small", "medium", "large"],
        default="base",
        help="Whisper model size (default: base)",
    )
    parser.add_argument("-l", "--language", help="ISO language code (auto-detect if omitted)")
    parser.add_argument(
        "-d",
        "--device",
        choices=["cpu", "cuda"],
        default="cpu",
        help="Inference device (default: cpu)",
    )
    parser.add_argument(
        "--speakers",
        action="store_true",
        help="Enable optional speaker diarization (requires pyannote.audio and HF_TOKEN)",
    )
    parser.add_argument(
        "--timestamps",
        action="store_true",
        help="Include timestamps when exporting txt format",
    )
    return parser


def run_worker_job(
    input_source: str,
    output_json_path: str,
    model_size: str = "base",
    language: str | None = None,
    device: str = "cpu",
    include_speakers: bool = False,
) -> int:
    """Execute transcription and write JSON output for the GUI worker subprocess."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    def progress_callback(progress: int) -> None:
        print(f"PROGRESS: {int(progress)}", file=sys.stderr, flush=True)

    try:
        transcriber = AudioTranscriber(model_size=model_size, language=language, device=device)
        result = transcriber.transcribe(
            input_source,
            include_speakers=include_speakers,
            progress_callback=progress_callback,
        )
        Path(output_json_path).write_text(
            json.dumps(result, ensure_ascii=False),
            encoding="utf-8",
        )
        return 0
    except Exception as exc:
        print(str(exc), file=sys.stderr, flush=True)
        return 1


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    args = build_arg_parser().parse_args()

    if args.output:
        output_path = Path(args.output)
    elif AudioTranscriber.is_web_url(args.input):
        output_path = Path(f"web_transcription.{args.format}")
    else:
        output_path = Path(args.input).with_suffix(f".{args.format}")

    def progress_callback(progress: int) -> None:
        bar_width = 28
        filled = int((progress / 100) * bar_width)
        bar = "#" * filled + "-" * (bar_width - filled)
        print(f"\r[{bar}] {progress:3d}%", end="", flush=True)
        if progress >= 100:
            print()

    try:
        transcriber = AudioTranscriber(
            model_size=args.model,
            language=args.language,
            device=args.device,
        )
        result = transcriber.transcribe(
            args.input,
            include_speakers=args.speakers,
            progress_callback=progress_callback,
        )
        saved_path = save_transcription(
            result,
            output_path,
            format=args.format,
            include_timestamps=args.timestamps,
            include_speakers=args.speakers,
        )

        print(f"\nSaved: {saved_path}")
        print(f"Model: {args.model} | Device: {args.device}")
        print(f"Language: {result.get('language', 'unknown')}")
        print(f"Duration: {result.get('duration', 0.0):.2f}s")
    except Exception as exc:
        print(f"\nError: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
