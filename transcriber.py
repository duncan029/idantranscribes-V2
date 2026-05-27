"""
Video/Audio to Text Transcriber
Transcribes video and audio files to text using OpenAI's Whisper model.
"""

import os
import sys
import argparse
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import json
from urllib.parse import urlparse

try:
    from faster_whisper import WhisperModel
except ImportError:
    print("Error: faster-whisper not installed. Install with: pip install faster-whisper")
    sys.exit(1)

try:
    import psutil
except ImportError:
    psutil = None

import subprocess

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

try:
    import torchaudio
except ImportError:
    torchaudio = None

try:
    import yt_dlp
except ImportError:
    yt_dlp = None

MOVIEPY_AVAILABLE = True  # Try native ffmpeg first


class AudioTranscriber:
    """Handles transcription of audio and video files."""

    DIARIZATION_MODELS = (
        "pyannote/speaker-diarization-community-1",
        "pyannote/speaker-diarization-3.1",
    )
    
    AUDIO_FORMATS = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.wma'}
    VIDEO_FORMATS = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.webm'}
    
    def __init__(self, model_size='base', language=None, device='cpu'):
        """
        Initialize the transcriber.
        
        Args:
            model_size: Size of Whisper model ('tiny', 'base', 'small', 'medium', 'large')
            language: Language code (e.g., 'en' for English). None for auto-detection.
            device: 'cpu' or 'cuda' for GPU acceleration
        """
        self.model_size = model_size
        self.language = language
        self.device = device
        
        if psutil:
            self.physical_cores = psutil.cpu_count(logical=False) or 4
        else:
            self.physical_cores = 4
            
        self.compute_type = "float16" if device == "cuda" else "int8"
        print(f"Loading Whisper model ({model_size}) on {device} with {self.compute_type} precision and {self.physical_cores} CPU threads...")
        self.model = WhisperModel(model_size, device=device, compute_type=self.compute_type, cpu_threads=self.physical_cores)
        print(f"Model loaded successfully!")

    @staticmethod
    def _emit_status(message):
        print(f"STATUS: {message}", file=sys.stderr, flush=True)

    @staticmethod
    def _emit_progress(progress_callback, progress):
        if progress_callback is None:
            return

        try:
            progress_callback(max(0, min(100, int(progress))))
        except Exception:
            pass

    @staticmethod
    def _resolve_tool_path(tool_name):
        """Find a bundled tool first, then fall back to PATH."""
        candidate_paths = []

        if getattr(sys, "frozen", False):
            executable_dir = Path(sys.executable).resolve().parent
            candidate_paths.append(executable_dir / tool_name)
            candidate_paths.append(Path(getattr(sys, "_MEIPASS", executable_dir)) / tool_name)
        else:
            candidate_paths.append(Path(__file__).resolve().parent / tool_name)

        for candidate in candidate_paths:
            if candidate.exists():
                return str(candidate)

        resolved = shutil.which(tool_name)
        if resolved:
            return resolved

        raise FileNotFoundError(f"{tool_name} not found")

    @classmethod
    def _resolve_ffmpeg_binary(cls):
        return cls._resolve_tool_path("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    
    def is_audio_file(self, file_path):
        """Check if file is an audio format."""
        return Path(file_path).suffix.lower() in self.AUDIO_FORMATS
    
    def is_video_file(self, file_path):
        """Check if file is a video format."""
        return Path(file_path).suffix.lower() in self.VIDEO_FORMATS

    @staticmethod
    def is_youtube_url(source):
        """Check if the source looks like a YouTube URL."""
        parsed = urlparse(str(source).strip())
        host = parsed.netloc.lower()
        return bool(host) and (
            "youtube.com" in host
            or "youtu.be" in host
            or "m.youtube.com" in host
            or "music.youtube.com" in host
        )

    @staticmethod
    def is_web_url(source):
        """Check if the source is a web URL."""
        parsed = urlparse(str(source).strip())
        return parsed.scheme in ('http', 'https')

    def _download_audio_from_youtube(self, url):
        """Download YouTube audio to a temporary MP3 file."""
        return self._download_audio_from_url(url)

    def _download_audio_from_url(self, url):
        """Download online video/audio from any web URL to a temporary WAV file."""
        if yt_dlp is None:
            raise RuntimeError("URL transcription requires yt-dlp. Install with: pip install yt-dlp")

        temp_dir = Path(tempfile.mkdtemp(prefix="idantranscribes_web_"))
        
        # Optimize format: request low bitrate audio to save download size & time
        # Enable concurrent fragment downloads for DASH/HLS native downloads
        ydl_opts = {
            "format": "bestaudio[abr<=96]/bestaudio",
            "outtmpl": str(temp_dir / "%(id)s.%(ext)s"),
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "concurrent_fragment_downloads": 5,
            "ffmpeg_location": str(Path(self._resolve_ffmpeg_binary()).parent),
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "wav",
                }
            ],
            "postprocessor_args": [
                "-ar", "16000",
                "-ac", "1",
                "-c:a", "pcm_s16le"
            ]
        }

        # Check if aria2c is available on the system PATH to enable multi-threaded downloads
        if shutil.which("aria2c"):
            ydl_opts["external_downloader"] = "aria2c"
            ydl_opts["external_downloader_args"] = ["-x", "8", "-s", "8"]

        print(f"Downloading audio from URL: {url}")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            expected = Path(ydl.prepare_filename(info)).with_suffix(".wav")
            if expected.exists():
                return expected, temp_dir

        candidates = [p for p in temp_dir.iterdir() if p.is_file() and p.suffix.lower() == ".wav"]
        if not candidates:
            candidates = [p for p in temp_dir.iterdir() if p.is_file() and p.suffix.lower() in self.AUDIO_FORMATS.union({".wav"})]
        if not candidates:
            raise RuntimeError("Audio download finished but no audio file was produced.")
        return max(candidates, key=lambda path: path.stat().st_mtime), temp_dir
    
    def extract_audio_from_video(self, video_path, output_audio_path=None):
        """Extract audio from video file using ffmpeg."""
        if output_audio_path is None:
            output_audio_path = str(Path(video_path).stem) + '_audio.wav'
        
        output_audio_path = Path(output_audio_path)
        
        # Check cache: reuse if exists to save processing time
        if output_audio_path.exists():
            print(f"Reusing existing extracted audio: {output_audio_path}")
            return str(output_audio_path)
            
        print("Extracting audio from video: {}".format(video_path))
        try:
            # Use ffmpeg to extract to direct 16kHz mono WAV PCM
            ffmpeg_binary = self._resolve_ffmpeg_binary()
            cmd = [
                ffmpeg_binary,
                '-i', str(video_path),
                '-ar', '16000',
                '-ac', '1',
                '-c:a', 'pcm_s16le',
                '-y', # Overwrite if exists (though we check first, this is safe)
                str(output_audio_path)
            ]
            subprocess.run(cmd, capture_output=True, check=True)
            print("Audio extracted to: {}".format(output_audio_path))
            return str(output_audio_path)
        except FileNotFoundError:
            raise RuntimeError(
                "ffmpeg not found. Install ffmpeg from https://ffmpeg.org/download.html"
            )
        except subprocess.CalledProcessError as e:
            print("Error extracting audio: {}".format(e.stderr.decode() if e.stderr else e))
            raise
    
    def transcribe(self, file_path, include_speakers=False, hf_token=None, progress_callback=None):
        """
        Transcribe audio or video file to text.
        
        Args:
            file_path: Path to audio or video file
            
        Returns:
            dict with transcription results
        """
        source = str(file_path).strip()
        cleanup_paths = []

        is_url = self.is_web_url(source)

        if is_url:
            audio_file, temp_dir = self._download_audio_from_url(source)
            cleanup_paths.extend([audio_file, temp_dir])
            file_path = Path(source)
        else:
            file_path = Path(source)
            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")
            audio_file = file_path
        
        # Handle video files
        if not is_url and self.is_video_file(file_path):
            audio_file = self.extract_audio_from_video(file_path)
            if audio_file != str(file_path):
                cleanup_paths.append(Path(audio_file))
        elif not is_url and not self.is_audio_file(file_path):
            raise ValueError(
                f"Unsupported file format: {file_path.suffix}\n"
                f"Audio formats: {', '.join(self.AUDIO_FORMATS)}\n"
                f"Video formats: {', '.join(self.VIDEO_FORMATS)}"
            )
        
        print(f"Transcribing: {file_path}")
        try:
            # faster-whisper transcribe returns a generator of segments, and transcription info
            # We use beam_size=5 as a sensible, robust default matching standard whisper base model.
            self._emit_status("Transcribing audio...")
            segments, info = self.model.transcribe(
                str(audio_file),
                language=self.language,
                beam_size=5
            )

            total_duration = float(getattr(info, "duration", 0.0) or 0.0)
            max_progress = 85 if include_speakers else 100
            
            # Consume the segments generator to perform transcription and build output format
            segments_list = []
            full_text = []
            last_progress = 0
            
            for segment in segments:
                segments_list.append({
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text
                })
                full_text.append(segment.text)

                if total_duration > 0:
                    current_progress = int((float(segment.end) / total_duration) * max_progress)
                else:
                    current_progress = max_progress

                current_progress = max(last_progress, min(max_progress, current_progress))
                last_progress = current_progress
                self._emit_progress(progress_callback, current_progress)
                
            result = {
                "text": "".join(full_text),
                "segments": segments_list,
                "language": info.language,
                "duration": info.duration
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

            return result
        except Exception as e:
            print(f"Error during transcription: {e}")
            raise
        finally:
            # Clean up temporary download directories and files
            for cleanup_path in cleanup_paths:
                try:
                    if isinstance(cleanup_path, Path):
                        if cleanup_path.is_dir():
                            shutil.rmtree(cleanup_path, ignore_errors=True)
                        elif cleanup_path.exists():
                            cleanup_path.unlink(missing_ok=True)
                except Exception:
                    pass

    def _apply_speaker_diarization(self, audio_file, result, hf_token=None, progress_callback=None):
        """Annotate Whisper segments with speaker labels using pyannote.audio."""
        try:
            from pyannote.audio import Pipeline
        except ImportError as exc:
            raise RuntimeError(
                "Speaker detection requires pyannote.audio. Install it with: pip install pyannote.audio"
            ) from exc

        hf_token = hf_token or os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_TOKEN")
        if not hf_token:
            raise RuntimeError(
                "Speaker detection requires a Hugging Face token. Set HF_TOKEN or HUGGINGFACE_TOKEN and retry."
            )

        pipeline = None
        last_error = None

        for model_id in self.DIARIZATION_MODELS:
            print(f"Loading speaker diarization pipeline: {model_id}")
            try:
                try:
                    pipeline = Pipeline.from_pretrained(
                        model_id,
                        token=hf_token,
                    )
                except TypeError:
                    pipeline = Pipeline.from_pretrained(
                        model_id,
                        use_auth_token=hf_token,
                    )
                break
            except Exception as exc:
                last_error = exc
                message = str(exc).lower()
                if "403" in message or "gated repo" in message or "authorized list" in message or "restricted" in message:
                    continue
                raise

        if pipeline is None:
            raise RuntimeError(
                "Speaker detection is not available because Hugging Face access is blocked. "
                "Open the model page for pyannote/speaker-diarization-community-1 or pyannote/speaker-diarization-3.1, "
                "log in, and accept the model conditions for your account."
            ) from last_error

        self._emit_status("Preparing speaker diarization...")
        self._emit_progress(progress_callback, 90)
        diarization_audio, temp_wav_path = self._prepare_diarization_audio(audio_file)
        try:
            self._emit_status("Running speaker diarization...")
            self._emit_progress(progress_callback, 95)
            diarization = pipeline(diarization_audio)
        finally:
            try:
                os.remove(temp_wav_path)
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

    def _prepare_diarization_audio(self, audio_file):
        """Prepare a 16 kHz mono WAV payload for pyannote without relying on TorchCodec."""
        if torchaudio is None:
            raise RuntimeError(
                "Speaker detection requires torchaudio to be installed correctly."
            )

        temp_wav = tempfile.NamedTemporaryFile(delete=False, suffix=".wav")
        temp_wav.close()

        try:
            cmd = [
                "ffmpeg",
                "-y",
                "-i",
                str(audio_file),
                "-ac",
                "1",
                "-ar",
                "16000",
                temp_wav.name,
            ]
            subprocess.run(cmd, capture_output=True, check=True)

            waveform, sample_rate = torchaudio.load(temp_wav.name)
            return {"waveform": waveform, "sample_rate": sample_rate}, temp_wav.name
        except Exception:
            try:
                os.remove(temp_wav.name)
            except Exception:
                pass
            raise

    @staticmethod
    def _assign_speaker_label(start, end, speaker_turns):
        """Pick the speaker with the strongest overlap for a Whisper segment."""
        overlaps = {}

        for turn_start, turn_end, speaker in speaker_turns:
            overlap = max(0.0, min(end, turn_end) - max(start, turn_start))
            if overlap > 0:
                overlaps[speaker] = overlaps.get(speaker, 0.0) + overlap

        if not overlaps:
            return "SPEAKER_1"

        return max(overlaps, key=overlaps.get)
    
    def save_transcription(self, result, output_path, format='txt'):
        """
        Save transcription to file.
        
        Args:
            result: Transcription result from whisper
            output_path: Path to save transcription
            format: Output format ('txt', 'json', 'vtt', 'srt')
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        if format == 'txt':
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(result['text'])
        
        elif format == 'json':
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
        
        elif format == 'vtt':
            self._save_vtt(result, output_path)
        
        elif format == 'srt':
            self._save_srt(result, output_path)
        
        else:
            raise ValueError(f"Unsupported format: {format}")
        
        print(f"Transcription saved to: {output_path}")
    
    def _save_vtt(self, result, output_path):
        """Save transcription in VTT format (with timestamps)."""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("WEBVTT\n\n")
            for segment in result.get('segments', []):
                start = self._format_timestamp(segment['start'])
                end = self._format_timestamp(segment['end'])
                f.write(f"{start} --> {end}\n")
                f.write(f"{segment['text'].strip()}\n\n")
    
    def _save_srt(self, result, output_path):
        """Save transcription in SRT format (subtitle format)."""
        with open(output_path, 'w', encoding='utf-8') as f:
            for i, segment in enumerate(result.get('segments', []), 1):
                start = self._format_timestamp(segment['start'], srt=True)
                end = self._format_timestamp(segment['end'], srt=True)
                f.write(f"{i}\n")
                f.write(f"{start} --> {end}\n")
                f.write(f"{segment['text'].strip()}\n\n")
    
    @staticmethod
    def _format_timestamp(seconds, srt=False):
        """Convert seconds to timestamp format."""
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)
        
        if srt:
            return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
        else:
            return f"{hours:02d}:{minutes:02d}:{secs:02d}.{millis:03d}"


def main():
    """Command-line interface for the transcriber."""
    parser = argparse.ArgumentParser(
        description='Transcribe audio and video files to text',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python transcriber.py audio.mp3
  python transcriber.py video.mp4 -o transcription.txt
  python transcriber.py audio.wav -o output.json -f json
  python transcriber.py song.mp3 -m tiny -l en
  python transcriber.py video.mp4 -d cuda  # Use GPU
        """
    )
    
    parser.add_argument('input', help='Path to audio or video file')
    parser.add_argument(
        '-o', '--output',
        help='Output file path (default: input_filename.txt)'
    )
    parser.add_argument(
        '-f', '--format',
        choices=['txt', 'json', 'vtt', 'srt'],
        default='txt',
        help='Output format (default: txt)'
    )
    parser.add_argument(
        '-m', '--model',
        choices=['tiny', 'base', 'small', 'medium', 'large'],
        default='base',
        help='Whisper model size (default: base)'
    )
    parser.add_argument(
        '-l', '--language',
        help='Language code (e.g., en, es, fr). Auto-detect if not specified.'
    )
    parser.add_argument(
        '-d', '--device',
        choices=['cpu', 'cuda'],
        default='cpu',
        help='Device to use for processing (default: cpu)'
    )
    
    args = parser.parse_args()

    def progress_callback(progress):
        bar_width = 28
        filled = int((progress / 100) * bar_width)
        bar = "#" * filled + "-" * (bar_width - filled)
        print(f"\r[{bar}] {progress:3d}%", end="", flush=True)
        if progress >= 100:
            print()
    
    # Determine output path
    if args.output:
        output_path = args.output
    else:
        input_path = Path(args.input)
        output_path = input_path.stem + '.' + args.format
    
    try:
        # Initialize transcriber
        transcriber = AudioTranscriber(
            model_size=args.model,
            language=args.language,
            device=args.device
        )
        
        # Transcribe
        result = transcriber.transcribe(args.input, progress_callback=progress_callback)
        
        # Save results
        transcriber.save_transcription(result, output_path, format=args.format)
        
        # Print summary
        print("\n" + "="*60)
        print("TRANSCRIPTION COMPLETE")
        print("="*60)
        print("Input file: {}".format(args.input))
        print("Output file: {}".format(output_path))
        print("Model: {}".format(args.model))
        print("Language: {}".format(result.get('language', 'auto-detected')))
        print("Duration: {} seconds".format(result.get('duration', 'N/A')))
        
    except Exception as e:
        print(f"\nError: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
