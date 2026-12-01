"""PyQt6 desktop interface for idanTranscribes."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

from transcriber import (
    AudioTranscriber,
    SUPPORTED_OUTPUT_FORMATS,
    format_transcription_text,
    run_worker_job,
    save_transcription,
)


def _maybe_run_worker() -> int | None:
    """Intercept subprocess worker invocations before starting Qt."""
    if "--worker" not in sys.argv:
        return None

    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--worker", action="store_true")
    parser.add_argument("--input", required=True)
    parser.add_argument("--output-json", required=True)
    parser.add_argument("--model", default="base")
    parser.add_argument("--language", default=None)
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--include-speakers", action="store_true")
    args, _ = parser.parse_known_args()

    return run_worker_job(
        input_source=args.input,
        output_json_path=args.output_json,
        model_size=args.model,
        language=args.language,
        device=args.device,
        include_speakers=args.include_speakers,
    )


if __name__ == "__main__":
    worker_exit = _maybe_run_worker()
    if worker_exit is not None:
        sys.exit(worker_exit)


from PyQt6.QtCore import Qt, QTimer  # noqa: E402
from PyQt6.QtGui import QDragEnterEvent, QDropEvent, QFont, QIcon  # noqa: E402
from PyQt6.QtWidgets import (  # noqa: E402
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from worker import TranscriptionWorker  # noqa: E402


class TranscriberApp(QMainWindow):
    """Desktop application for local media and URL transcription."""

    APP_NAME = "idanTranscribes"

    def __init__(self):
        super().__init__()
        self.setWindowTitle("idanTranscribes — Audio & Video Transcription")
        icon_path = Path(__file__).resolve().parent / "assets" / "icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.selected_file: str | None = None
        self.transcription_result: dict | None = None
        self.worker: TranscriptionWorker | None = None
        self.current_rendered_text = ""
        self.elapsed_seconds = 0

        self.config_path = self.get_config_path()
        self.user_config = self.load_user_config()
        self.device = self._detect_device()

        self.start_timer = QTimer(self)
        self.start_timer.timeout.connect(self.update_elapsed_time)

        self.setup_styles()
        self.configure_responsive_window()
        self.setup_ui()
        self.center_window()
        self.setAcceptDrops(True)

    @staticmethod
    def _detect_device() -> str:
        try:
            import torch

            return "cuda" if torch.cuda.is_available() else "cpu"
        except ImportError:
            return "cpu"

    @staticmethod
    def clamp(value: int, minimum: int, maximum: int) -> int:
        return max(minimum, min(value, maximum))

    def get_config_path(self) -> Path:
        base_dir = Path(os.getenv("APPDATA", str(Path.home())))
        return base_dir / self.APP_NAME / "config.json"

    def load_user_config(self) -> dict:
        if self.config_path.exists():
            try:
                return json.loads(self.config_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def save_user_config(self) -> None:
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self.config_path.write_text(json.dumps(self.user_config, indent=2), encoding="utf-8")
        except Exception as exc:
            QMessageBox.warning(self, "Settings Save Failed", f"Could not save settings:\n{exc}")

    def get_speaker_token(self) -> str | None:
        token = (
            self.user_config.get("hf_token")
            or os.getenv("HF_TOKEN")
            or os.getenv("HUGGINGFACE_TOKEN")
            or ""
        ).strip()
        if token:
            return token

        token, ok = QInputDialog.getText(
            self,
            "Hugging Face Token Required",
            "Enter your Hugging Face token for speaker diarization:",
            QLineEdit.EchoMode.Password,
        )
        if not ok or not token.strip():
            return None

        token = token.strip()
        remember = QMessageBox.question(
            self,
            "Save Token Locally",
            "Save this token in your local user config for future runs?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if remember == QMessageBox.StandardButton.Yes:
            self.user_config["hf_token"] = token
            self.save_user_config()

        return token

    def configure_responsive_window(self) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            geometry = screen.availableGeometry()
            screen_width, screen_height = geometry.width(), geometry.height()
        else:
            screen_width, screen_height = 1280, 900

        self.window_width = self.clamp(int(screen_width * 0.86), 940, 1280)
        self.window_height = self.clamp(int(screen_height * 0.90), 740, 900)
        self.left_panel_width = self.clamp(int(self.window_width * 0.29), 290, 350)

        self.setMinimumSize(860, 620)
        self.resize(self.window_width, self.window_height)

    def center_window(self) -> None:
        screen = self.screen() or QApplication.primaryScreen()
        if not screen:
            return
        frame = self.frameGeometry()
        frame.moveCenter(screen.availableGeometry().center())
        self.move(frame.topLeft())

    def setup_styles(self) -> None:
        self.colors = {
            "bg": "#0F141B",
            "surface": "#161E29",
            "input": "#1D2735",
            "border": "#2B394B",
            "accent": "#2DD4BF",
            "accent_hover": "#14B8A6",
            "accent_pressed": "#0D9488",
            "text": "#F1F5F9",
            "muted": "#94A3B8",
            "success": "#34D399",
            "error": "#F87171",
            "error_hover": "#EF4444",
        }

        self.setStyleSheet(
            f"""
            QMainWindow, QWidget {{
                background-color: {self.colors['bg']};
                color: {self.colors['text']};
                font-family: 'Segoe UI', sans-serif;
            }}
            #headerFrame {{
                background-color: {self.colors['surface']};
                border: 1px solid {self.colors['border']};
                border-radius: 8px;
            }}
            QGroupBox {{
                background-color: {self.colors['surface']};
                border: 1px solid {self.colors['border']};
                border-radius: 8px;
                margin-top: 8px;
                padding: 10px 10px 8px 10px;
                font-weight: 600;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 4px;
                color: {self.colors['muted']};
            }}
            QPushButton {{
                background-color: {self.colors['accent']};
                color: #081016;
                border: none;
                border-radius: 6px;
                padding: 8px 14px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['accent_hover']};
            }}
            QPushButton:pressed {{
                background-color: {self.colors['accent_pressed']};
            }}
            QPushButton:disabled {{
                background-color: {self.colors['border']};
                color: {self.colors['muted']};
            }}
            QPushButton#secondaryBtn {{
                background-color: {self.colors['input']};
                color: {self.colors['text']};
                border: 1px solid {self.colors['border']};
            }}
            QPushButton#secondaryBtn:hover {{
                border-color: {self.colors['accent']};
            }}
            QPushButton#stopBtn {{
                background-color: {self.colors['error']};
                color: #081016;
            }}
            QPushButton#stopBtn:hover {{
                background-color: {self.colors['error_hover']};
            }}
            QLineEdit, QComboBox, QTextEdit {{
                background-color: {self.colors['input']};
                color: {self.colors['text']};
                border: 1px solid {self.colors['border']};
                border-radius: 6px;
                padding: 6px 8px;
                font-size: 12px;
            }}
            QLineEdit:focus, QComboBox:focus, QTextEdit:focus {{
                border-color: {self.colors['accent']};
            }}
            QTextEdit {{
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                line-height: 1.5;
            }}
            QComboBox QAbstractItemView {{
                background-color: {self.colors['surface']};
                color: {self.colors['text']};
                selection-background-color: {self.colors['accent']};
                selection-color: #081016;
            }}
            QProgressBar {{
                background-color: {self.colors['input']};
                border: 1px solid {self.colors['border']};
                border-radius: 4px;
                text-align: center;
                height: 18px;
            }}
            QProgressBar::chunk {{
                background-color: {self.colors['accent']};
                border-radius: 3px;
            }}
            QCheckBox {{
                color: {self.colors['text']};
                spacing: 8px;
                padding: 4px 2px;
                font-size: 12px;
            }}
            """
        )

    def setup_ui(self) -> None:
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(18, 18, 18, 18)
        main_layout.setSpacing(14)

        self.create_header(main_layout)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(16)
        content_layout.addWidget(self.create_left_panel(), 0)
        content_layout.addWidget(self.create_right_panel(), 1)

        main_layout.addLayout(content_layout, 1)

    def create_header(self, layout: QVBoxLayout) -> None:
        header_frame = QFrame()
        header_frame.setObjectName("headerFrame")
        header_frame.setMaximumHeight(80)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(18, 10, 18, 10)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title = QLabel("idanTranscribes")
        title.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        title.setStyleSheet(f"color: {self.colors['accent']}; background: transparent;")
        text_layout.addWidget(title)

        subtitle = QLabel(
            f"Local Whisper transcription for audio, video, and media URLs ({self.device.upper()})"
        )
        subtitle.setStyleSheet(f"color: {self.colors['muted']}; font-size: 12px; background: transparent;")
        text_layout.addWidget(subtitle)

        header_layout.addLayout(text_layout)
        header_layout.addStretch()
        layout.addWidget(header_frame)

    def create_left_panel(self) -> QWidget:
        container = QWidget()
        container.setFixedWidth(self.left_panel_width)
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 4, 0)
        layout.setSpacing(6)

        # URL Input
        source_group = QGroupBox("Media URL")
        source_layout = QVBoxLayout(source_group)
        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("Paste http(s) video or audio URL...")
        source_layout.addWidget(self.source_input)
        layout.addWidget(source_group)

        # Local File
        file_group = QGroupBox("Local File")
        file_layout = QVBoxLayout(file_group)
        self.file_label = QLabel("Drop a file anywhere or browse")
        self.file_label.setStyleSheet(f"color: {self.colors['muted']}; background: transparent;")
        self.file_label.setWordWrap(True)
        file_layout.addWidget(self.file_label)

        browse_btn = QPushButton("Browse Files...")
        browse_btn.setObjectName("secondaryBtn")
        browse_btn.clicked.connect(self.browse_file)
        file_layout.addWidget(browse_btn)
        layout.addWidget(file_group)

        # Settings
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout(settings_group)
        settings_layout.setSpacing(5)

        settings_layout.addWidget(self._field_label("Model Size"))
        self.model_combo = QComboBox()
        self.model_combo.addItems(["tiny", "base", "small", "medium", "large"])
        self.model_combo.setCurrentText("base")
        settings_layout.addWidget(self.model_combo)

        settings_layout.addWidget(self._field_label("Language"))
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(["auto", "en", "es", "fr", "de", "zh", "ja", "ko", "pt", "ru"])
        settings_layout.addWidget(self.lang_combo)

        settings_layout.addWidget(self._field_label("Export Format"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(list(SUPPORTED_OUTPUT_FORMATS))
        settings_layout.addWidget(self.format_combo)

        self.timestamps_check = QCheckBox("Include Timestamps")
        self.timestamps_check.setChecked(True)
        self.timestamps_check.toggled.connect(self._refresh_rendered_preview)
        settings_layout.addWidget(self.timestamps_check)

        self.speakers_check = QCheckBox("Detect Speakers (pyannote)")
        self.speakers_check.setChecked(False)
        self.speakers_check.toggled.connect(self.on_speakers_toggled)
        settings_layout.addWidget(self.speakers_check)

        layout.addWidget(settings_group)
        layout.addStretch()

        scroll.setWidget(panel)
        container_layout.addWidget(scroll, 1)

        # Status & Run Controls
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout(status_group)
        status_layout.setSpacing(8)

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet(f"color: {self.colors['success']}; background: transparent;")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.status_label.setFixedHeight(22)
        status_layout.addWidget(self.status_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setRange(0, 100)
        status_layout.addWidget(self.progress_bar)

        self.time_label = QLabel("")
        self.time_label.setStyleSheet(f"color: {self.colors['muted']}; font-size: 11px; background: transparent;")
        self.time_label.setVisible(False)
        status_layout.addWidget(self.time_label)

        btn_layout = QHBoxLayout()
        self.transcribe_btn = QPushButton("Start Transcription")
        self.transcribe_btn.setMinimumHeight(40)
        self.transcribe_btn.clicked.connect(self.start_transcription)
        btn_layout.addWidget(self.transcribe_btn)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setObjectName("stopBtn")
        self.stop_btn.setMinimumHeight(40)
        self.stop_btn.setVisible(False)
        self.stop_btn.clicked.connect(self.stop_transcription)
        btn_layout.addWidget(self.stop_btn)

        status_layout.addLayout(btn_layout)
        container_layout.addWidget(status_group)
        return container

    def _field_label(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet(f"color: {self.colors['muted']}; font-size: 11px; background: transparent;")
        return label

    def create_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        output_group = QGroupBox("Transcript Preview")
        output_layout = QVBoxLayout(output_group)

        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setPlaceholderText(
            "Select a local audio/video file or paste a URL to begin.\n\n"
            "Audio: MP3, WAV, M4A, FLAC, OGG, WMA\n"
            "Video: MP4, AVI, MOV, MKV, FLV, WMV, WEBM"
        )
        output_layout.addWidget(self.output_text)
        layout.addWidget(output_group, 1)

        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Save Transcript")
        save_btn.clicked.connect(self.save_current_transcription)
        btn_layout.addWidget(save_btn)

        copy_btn = QPushButton("Copy Text")
        copy_btn.setObjectName("secondaryBtn")
        copy_btn.clicked.connect(self.copy_to_clipboard)
        btn_layout.addWidget(copy_btn)

        clear_btn = QPushButton("Clear")
        clear_btn.setObjectName("secondaryBtn")
        clear_btn.clicked.connect(self.clear_output)
        btn_layout.addWidget(clear_btn)

        layout.addLayout(btn_layout)
        return panel

    def browse_file(self) -> None:
        filetypes = (
            "Media Files (*.mp3 *.wav *.m4a *.flac *.ogg *.wma *.mp4 *.avi *.mov *.mkv *.flv *.wmv *.webm);;"
            "All Files (*.*)"
        )
        filename, _ = QFileDialog.getOpenFileName(self, "Select Media File", "", filetypes)
        if filename:
            self.source_input.clear()
            self.load_file(filename)

    def load_file(self, filepath: str) -> None:
        self.selected_file = filepath
        path = Path(filepath)
        size_mb = path.stat().st_size / (1024 * 1024)
        self.file_label.setText(f"{path.name} ({size_mb:.1f} MB)")
        self.set_status("File loaded. Ready to transcribe.", "success")

    def get_transcription_source(self) -> str | None:
        url_text = self.source_input.text().strip()
        if url_text:
            return url_text
        return self.selected_file

    def get_default_output_name(self, output_format: str) -> str:
        source = self.get_transcription_source()
        if source and AudioTranscriber.is_web_url(source):
            return f"web_transcription.{output_format}"
        if source:
            return f"{Path(source).stem}.{output_format}"
        return f"transcription.{output_format}"

    def start_transcription(self) -> None:
        source = self.get_transcription_source()
        if not source:
            QMessageBox.warning(self, "No Source Selected", "Select a media file or paste a URL first.")
            return

        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "Busy", "A transcription job is already running.")
            return

        speaker_token = None
        if self.speakers_check.isChecked():
            speaker_token = self.get_speaker_token()
            if not speaker_token:
                return

        self.transcribe_btn.setEnabled(False)
        self.stop_btn.setVisible(True)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.time_label.setVisible(True)
        self.elapsed_seconds = 0
        self.time_label.setText("Elapsed: 0m 0s")
        self.start_timer.start(1000)

        self.worker = TranscriptionWorker(
            file_path=source,
            model_size=self.model_combo.currentText(),
            language=self.lang_combo.currentText(),
            include_timestamps=self.timestamps_check.isChecked(),
            include_speakers=self.speakers_check.isChecked(),
            speaker_token=speaker_token,
            device=self.device,
        )
        self.worker.finished.connect(self.on_transcription_finished)
        self.worker.error.connect(self.on_transcription_error)
        self.worker.result_ready.connect(self.on_result_ready)
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.status_changed.connect(self.set_status)
        self.worker.time_update.connect(self.on_time_update)
        self.worker.start()

    def stop_transcription(self) -> None:
        if self.worker and self.worker.isRunning():
            self.stop_btn.setEnabled(False)
            self.worker.stop()
            self.worker.wait(2500)

    def on_speakers_toggled(self, checked: bool) -> None:
        if not checked or self.user_config.get("skip_speaker_warning"):
            return

        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("Speaker Diarization Notice")
        msg_box.setText(
            "Speaker diarization runs pyannote.audio after Whisper transcription, which adds processing "
            "time and requires a Hugging Face access token with accepted model terms.\n\n"
            "Continue with speaker detection enabled?"
        )
        msg_box.setIcon(QMessageBox.Icon.Information)
        yes_btn = msg_box.addButton(QMessageBox.StandardButton.Yes)
        msg_box.addButton(QMessageBox.StandardButton.No)
        msg_box.setDefaultButton(yes_btn)

        dont_remind = QCheckBox("Do not remind me again")
        msg_box.setCheckBox(dont_remind)
        msg_box.exec()

        if msg_box.clickedButton() == yes_btn:
            if dont_remind.isChecked():
                self.user_config["skip_speaker_warning"] = True
                self.save_user_config()
        else:
            self.speakers_check.blockSignals(True)
            self.speakers_check.setChecked(False)
            self.speakers_check.blockSignals(False)

    def on_result_ready(self, result: dict) -> None:
        self.transcription_result = result
        self._refresh_rendered_preview()

    def _refresh_rendered_preview(self) -> None:
        if not self.transcription_result:
            return
        self.current_rendered_text = format_transcription_text(
            self.transcription_result,
            include_timestamps=self.timestamps_check.isChecked(),
            include_speakers=self.speakers_check.isChecked(),
        )
        self.output_text.setPlainText(self.current_rendered_text)

    def update_elapsed_time(self) -> None:
        self.elapsed_seconds += 1
        mins, secs = divmod(self.elapsed_seconds, 60)
        self.time_label.setText(f"Elapsed: {mins}m {secs}s")

    def on_time_update(self, time_info: str) -> None:
        self.time_label.setText(time_info)

    def on_transcription_finished(self) -> None:
        if self.start_timer.isActive():
            self.start_timer.stop()
        self.transcribe_btn.setEnabled(True)
        self.stop_btn.setVisible(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.elapsed_seconds = 0

    def on_transcription_error(self, error_msg: str) -> None:
        self.on_transcription_finished()
        self.time_label.setVisible(False)
        self.set_status("Transcription failed.", "error")
        QMessageBox.critical(self, "Transcription Error", error_msg)

    def save_current_transcription(self) -> None:
        if not self.transcription_result:
            QMessageBox.warning(self, "Nothing to Save", "Transcribe a file or URL first.")
            return

        output_format = self.format_combo.currentText()
        default_name = self.get_default_output_name(output_format)
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Transcript",
            default_name,
            f"{output_format.upper()} Files (*.{output_format});;All Files (*.*)",
        )
        if not filename:
            return

        try:
            save_transcription(
                self.transcription_result,
                filename,
                format=output_format,
                include_timestamps=self.timestamps_check.isChecked(),
                include_speakers=self.speakers_check.isChecked(),
            )
            self.set_status(f"Saved to {Path(filename).name}", "success")
            QMessageBox.information(self, "Saved", f"Transcript saved to:\n{filename}")
        except Exception as exc:
            QMessageBox.critical(self, "Save Error", str(exc))

    def copy_to_clipboard(self) -> None:
        if not self.transcription_result:
            QMessageBox.warning(self, "Nothing to Copy", "Transcribe a file or URL first.")
            return

        text = self.current_rendered_text or format_transcription_text(
            self.transcription_result,
            include_timestamps=self.timestamps_check.isChecked(),
            include_speakers=self.speakers_check.isChecked(),
        )
        QApplication.clipboard().setText(text)
        self.set_status("Copied transcript to clipboard.", "success")

    def clear_output(self) -> None:
        self.output_text.clear()
        self.transcription_result = None
        self.current_rendered_text = ""
        self.set_status("Output cleared.", "info")

    def set_status(self, message: str, status_type: str = "info") -> None:
        normalized = str(message).strip()
        lower = normalized.lower()
        if status_type == "success" or "complete" in lower:
            color = self.colors["success"]
        elif status_type == "error" or "error" in lower or "failed" in lower:
            color = self.colors["error"]
        else:
            color = self.colors["accent"]

        available_width = max(180, self.status_label.width() - 8)
        elided = self.status_label.fontMetrics().elidedText(
            normalized, Qt.TextElideMode.ElideRight, available_width
        )
        self.status_label.setStyleSheet(f"color: {color}; background: transparent;")
        self.status_label.setToolTip(normalized)
        self.status_label.setText(elided)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        for url in event.mimeData().urls():
            filepath = url.toLocalFile()
            if filepath and Path(filepath).is_file():
                self.source_input.clear()
                self.load_file(filepath)
                break


def main() -> None:
    app = QApplication(sys.argv)
    window = TranscriberApp()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
