"""Subprocess-backed Qt transcription worker supporting clean mid-run termination."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

from PyQt6.QtCore import QThread, pyqtSignal


class TranscriptionWorker(QThread):
    """Runs transcription in a child process so Stop can terminate inference immediately."""

    finished = pyqtSignal()
    error = pyqtSignal(str)
    result_ready = pyqtSignal(dict)
    status_changed = pyqtSignal(str)
    time_update = pyqtSignal(str)
    progress_updated = pyqtSignal(int)

    def __init__(
        self,
        file_path: str,
        model_size: str,
        language: str | None,
        include_timestamps: bool = True,
        include_speakers: bool = False,
        speaker_token: str | None = None,
        device: str = "cpu",
    ):
        super().__init__()
        self.file_path = file_path
        self.model_size = model_size
        self.language = language if language and language != "auto" else None
        self.include_timestamps = include_timestamps
        self.include_speakers = include_speakers
        self.speaker_token = speaker_token
        self.device = device
        self.is_running = True
        self.start_time: float | None = None
        self.process: subprocess.Popen | None = None

    def stop(self) -> None:
        """Terminate the transcription subprocess."""
        self.is_running = False
        if self.process and self.process.poll() is None:
            try:
                self.status_changed.emit("Stopping transcription...")
                self.process.terminate()
                try:
                    self.process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    self.process.kill()
                    self.process.wait(timeout=2)
                self.status_changed.emit("Transcription stopped by user.")
            except Exception as exc:
                self.status_changed.emit(f"Error stopping transcription: {exc}")

    def _build_worker_command(self, output_path: str) -> list[str]:
        """Build the subprocess command for both source execution and PyInstaller frozen builds."""
        if getattr(sys, "frozen", False):
            cmd = [sys.executable]
        else:
            cmd = [sys.executable, str(Path(__file__).resolve().with_name("gui.py"))]

        cmd.extend(
            [
                "--worker",
                "--input",
                str(self.file_path),
                "--output-json",
                output_path,
                "--model",
                self.model_size,
                "--device",
                self.device,
            ]
        )
        if self.language:
            cmd.extend(["--language", self.language])
        if self.include_speakers:
            cmd.append("--include-speakers")
        return cmd

    def run(self) -> None:
        temp_output_path: str | None = None
        try:
            self.start_time = time.time()
            if not self.is_running:
                self.status_changed.emit("Cancelled")
                self.finished.emit()
                return

            self.status_changed.emit("Starting worker process...")
            temp_output = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
            temp_output_path = temp_output.name
            temp_output.close()

            env = os.environ.copy()
            env["PYTHONUTF8"] = "1"
            if self.speaker_token:
                env["HF_TOKEN"] = self.speaker_token

            creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
            self.process = subprocess.Popen(
                self._build_worker_command(temp_output_path),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                env=env,
                creationflags=creationflags,
            )

            stderr_lines: list[str] = []
            if self.process.stderr is not None:
                while True:
                    line = self.process.stderr.readline()
                    if line:
                        stderr_lines.append(line)
                        self._handle_stderr_line(line)
                        continue
                    if self.process.poll() is not None:
                        break
            else:
                self.process.wait()

            elapsed = time.time() - self.start_time
            if self.process.returncode == 0 and self.is_running:
                raw = Path(temp_output_path).read_text(encoding="utf-8")
                try:
                    result = json.loads(raw or "{}")
                except json.JSONDecodeError as exc:
                    raise RuntimeError(f"Failed to parse transcription output: {exc}") from exc

                self.result_ready.emit(result)
                self.progress_updated.emit(100)
                self.time_update.emit(f"Completed in {int(elapsed)}s")
                self.status_changed.emit("Transcription complete.")
            elif not self.is_running:
                self.time_update.emit(f"Cancelled after {int(elapsed)}s")
                self.status_changed.emit("Transcription stopped by user.")
            else:
                message = "".join(stderr_lines).strip() or "Transcription process failed."
                self.error.emit(message)
                self.status_changed.emit("Transcription failed.")

            self.finished.emit()
        except Exception as exc:
            if self.is_running:
                self.error.emit(str(exc))
                self.status_changed.emit(f"Error: {exc}")
            self.finished.emit()
        finally:
            if temp_output_path:
                try:
                    Path(temp_output_path).unlink(missing_ok=True)
                except Exception:
                    pass

    def _handle_stderr_line(self, line: str) -> None:
        stripped = line.strip()
        if not stripped:
            return
        if stripped.startswith("PROGRESS:"):
            try:
                value = int(stripped.split(":", 1)[1].strip())
                self.progress_updated.emit(max(0, min(100, value)))
            except ValueError:
                pass
            return
        if stripped.startswith("STATUS:"):
            self.status_changed.emit(stripped.split(":", 1)[1].strip())
            return
        self.status_changed.emit(stripped)
