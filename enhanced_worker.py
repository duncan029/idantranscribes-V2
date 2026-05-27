"""
Enhanced transcription worker with proper subprocess-based stop capability.
This allows actual interruption of Whisper transcription.
"""

import sys
import subprocess
import json
import time
import tempfile
from pathlib import Path
from PyQt6.QtCore import QThread, pyqtSignal

sys.path.insert(0, str(Path(__file__).parent))


class EnhancedTranscriptionWorker(QThread):
    """Enhanced worker that runs transcription in a subprocess."""

    finished = pyqtSignal()
    error = pyqtSignal(str)
    result_ready = pyqtSignal(dict)
    status_changed = pyqtSignal(str)
    time_update = pyqtSignal(str)
    progress_updated = pyqtSignal(int)

    def __init__(
        self,
        file_path,
        model_size,
        language,
        include_timestamps=True,
        include_speakers=False,
        speaker_token=None,
        device='cpu',
    ):
        super().__init__()
        self.file_path = file_path
        self.model_size = model_size
        self.language = language if language != 'auto' else None
        self.include_timestamps = include_timestamps
        self.include_speakers = include_speakers
        self.speaker_token = speaker_token
        self.device = device
        self.is_running = True
        self.start_time = None
        self.process = None

    def stop(self):
        """Force-terminate the transcription process."""
        self.is_running = False
        if self.process:
            try:
                self.status_changed.emit("Terminating transcription...")
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait()
                self.status_changed.emit("Transcription terminated by user")
            except Exception as exc:
                self.status_changed.emit(f"Error stopping: {str(exc)}")

    def run(self):
        """Run transcription in a subprocess."""
        temp_output_path = None
        try:
            self.status_changed.emit("Initializing model...")
            self.start_time = time.time()

            if not self.is_running:
                self.status_changed.emit("Cancelled")
                self.finished.emit()
                return

            self.status_changed.emit("Transcribing...")

            temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
            temp_output_path = temp_output.name
            temp_output.close()

            cmd = [
                sys.executable,
                "-c",
                self._get_transcriber_script(temp_output_path),
            ]

            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )

            stderr_pipe = self.process.stderr
            if stderr_pipe is None:
                raise RuntimeError("Failed to open transcription stderr pipe.")

            stderr_lines = []
            while True:
                line = stderr_pipe.readline()
                if line:
                    stderr_lines.append(line)
                    self._handle_stderr_line(line)
                    continue

                if self.process.poll() is not None:
                    break

            stderr = "".join(stderr_lines)
            elapsed = time.time() - self.start_time

            if self.process.returncode == 0 and self.is_running:
                result_text = ""
                try:
                    result_text = Path(temp_output_path).read_text(encoding="utf-8")
                    result = json.loads(result_text or "{}")
                except json.JSONDecodeError:
                    raise RuntimeError(f"Failed to parse transcription result: {result_text}")

                self.result_ready.emit(result)
                self.progress_updated.emit(100)
                self.time_update.emit(f"Completed in {int(elapsed)} seconds")
                self.status_changed.emit("Completed successfully!")
            elif not self.is_running:
                self.time_update.emit(f"Cancelled after {int(elapsed)} seconds")
                self.status_changed.emit("Cancelled by user")
            else:
                self.error.emit(stderr.strip() or "Transcription failed.")

            self.finished.emit()

        except Exception as exc:
            if self.is_running:
                self.error.emit(str(exc))
                self.status_changed.emit(f"Error: {str(exc)}")
            self.finished.emit()
        finally:
            if temp_output_path:
                try:
                    Path(temp_output_path).unlink(missing_ok=True)
                except Exception:
                    pass

    def _handle_stderr_line(self, line):
        """Parse progress and status markers from the child process."""
        stripped = line.strip()
        if not stripped:
            return

        if stripped.startswith("PROGRESS:"):
            try:
                progress_value = int(stripped.split(":", 1)[1].strip())
            except ValueError:
                return
            self.progress_updated.emit(max(0, min(100, progress_value)))
            return

        if stripped.startswith("STATUS:"):
            self.status_changed.emit(stripped.split(":", 1)[1].strip())
            return

        self.status_changed.emit(stripped)

    def _get_transcriber_script(self, output_path):
        """Return Python script to run transcriber in subprocess."""
        parent_dir = str(Path(__file__).parent)
        return f'''
import json
import os
import sys
from pathlib import Path
from contextlib import redirect_stdout

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, {repr(parent_dir)})
from transcriber import AudioTranscriber

def progress_callback(progress):
    print(f"PROGRESS: {{int(progress)}}", file=sys.stderr, flush=True)

token = {repr(self.speaker_token)}
try:
    with redirect_stdout(sys.stderr):
        transcriber = AudioTranscriber(
            model_size={repr(self.model_size)},
            language={repr(self.language)},
            device={repr(self.device)}
        )
        result = transcriber.transcribe(
            {repr(self.file_path)},
            include_speakers={self.include_speakers},
            hf_token=token,
            progress_callback=progress_callback
        )
    Path({repr(output_path)}).write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
    sys.exit(0)
except Exception as exc:
    print(str(exc), file=sys.stderr)
    sys.exit(1)
'''
