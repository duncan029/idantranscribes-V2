"""
Premium Modern idanTranscribes GUI with PyQt6
Advanced features: Modern design, smooth animations, real-time feedback
"""

import sys
import os
import json
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QComboBox, QProgressBar, QTextEdit, QFileDialog, QMessageBox,
    QFrame, QGroupBox, QApplication, QCheckBox, QScrollArea, QSizePolicy, QInputDialog, QLineEdit
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer, QMimeData
import time
from PyQt6.QtGui import QIcon, QFont, QDragEnterEvent, QDropEvent, QColor, QPixmap
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))
from transcriber import AudioTranscriber


class TranscriptionWorker(QThread):
    """Background worker thread for transcription."""
    
    finished = pyqtSignal()
    error = pyqtSignal(str)
    result_ready = pyqtSignal(dict)
    status_changed = pyqtSignal(str)
    time_update = pyqtSignal(str)
    progress_updated = pyqtSignal(int)
    
    def __init__(self, file_path, model_size, language, include_timestamps=True, include_speakers=False, speaker_token=None, device='cpu'):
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
        """Request cancellation of the transcription run."""
        self.is_running = False
        self.status_changed.emit("Stopping...")

    def run(self):
        try:
            if not self.is_running:
                self.status_changed.emit("Cancelled")
                return

            self.status_changed.emit("Initializing model...")
            self.start_time = time.time()
            self.status_changed.emit("Transcribing...")

            transcriber = AudioTranscriber(
                model_size=self.model_size,
                language=self.language,
                device=self.device,
            )

            def progress_callback(progress_value):
                if self.is_running:
                    self.progress_updated.emit(max(0, min(100, int(progress_value))))

            result = transcriber.transcribe(
                self.file_path,
                include_speakers=self.include_speakers,
                hf_token=self.speaker_token,
                progress_callback=progress_callback,
            )

            elapsed = time.time() - self.start_time
            if self.is_running:
                self.result_ready.emit(result)
                self.progress_updated.emit(100)
                self.time_update.emit(f"Completed in {int(elapsed)} seconds")
                self.status_changed.emit("Completed successfully!")
            else:
                self.time_update.emit(f"Cancelled after {int(elapsed)} seconds")
                self.status_changed.emit("Cancelled by user")

            self.finished.emit()

        except Exception as exc:
            if self.is_running:
                self.error.emit(str(exc))
                self.status_changed.emit(f"Error: {str(exc)}")
            self.finished.emit()


class ModernTranscriberApp(QMainWindow):
    """Modern PyQt6 Transcriber Application."""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("idanTranscribes - Modern Audio/Video Transcription")
        self.logo_path = Path(__file__).parent / "logo" / "idanTranscribes.png"
        if self.logo_path.exists():
            self.setWindowIcon(QIcon(str(self.logo_path)))
        
        # Application state
        self.selected_file = None
        self.transcription_result = None
        self.worker = None
        self.window_width = 0
        self.window_height = 0
        self.left_panel_width = 0
        self.current_rendered_text = ""
        self.app_name = "idanTranscribes"
        self.config_path = self.get_config_path()
        self.user_config = self.load_user_config()
        
        # Auto-detect CUDA device
        try:
            import torch
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
            if self.device == "cuda":
                print(f"CUDA detected. Using GPU for transcription.")
        except ImportError:
            self.device = "cpu"
        
        # Setup UI
        self.setup_styles()
        self.configure_responsive_window()
        self.setup_ui()
        self.center_window()
        
        # Setup drag-drop
        self.setAcceptDrops(True)

    def clamp(self, value, minimum, maximum):
        """Clamp a numeric value to a range."""
        return max(minimum, min(value, maximum))

    def get_config_path(self):
        """Return the per-user config file path."""
        base_dir = Path(os.getenv("APPDATA", str(Path.home())))
        return base_dir / self.app_name / "config.json"

    def load_user_config(self):
        """Load local user settings if they exist."""
        if self.config_path.exists():
            try:
                return json.loads(self.config_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def save_user_config(self):
        """Persist local user settings."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            self.config_path.write_text(json.dumps(self.user_config, indent=2), encoding="utf-8")
        except Exception as exc:
            QMessageBox.warning(self, "Config Save Failed", f"Could not save settings locally:\n{exc}")

    def get_speaker_token(self):
        """Resolve speaker token from config, environment, or prompt."""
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
            "Speaker Detection Token",
            "Enter your Hugging Face token for speaker detection:",
            QLineEdit.EchoMode.Password,
        )
        if not ok or not token.strip():
            return None

        token = token.strip()
        remember = QMessageBox.question(
            self,
            "Save Token",
            "Save this token locally for this user?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if remember == QMessageBox.StandardButton.Yes:
            self.user_config["hf_token"] = token
            self.save_user_config()

        return token

    def configure_responsive_window(self):
        """Size the window relative to the current screen."""
        try:
            screen = QApplication.primaryScreen()
            if screen:
                geometry = screen.availableGeometry()
                screen_width = geometry.width()
                screen_height = geometry.height()
            else:
                screen_width = 1280
                screen_height = 900
        except:
            screen_width = 1280
            screen_height = 900

        self.window_width = self.clamp(int(screen_width * 0.84), 900, 1280)
        self.window_height = self.clamp(int(screen_height * 0.86), 660, 860)
        self.left_panel_width = self.clamp(int(self.window_width * 0.28), 260, 340)

        self.setMinimumSize(860, 620)
        self.resize(self.window_width, self.window_height)
    
    def center_window(self):
        """Center window on screen."""
        frame = self.frameGeometry()
        center = self.screen().availableGeometry().center()
        frame.moveCenter(center)
        self.move(frame.topLeft())
    
    def setup_styles(self):
        """Setup application styles."""
        # Color scheme
        self.colors = {
            'bg_dark': '#0f0f1e',
            'bg_secondary': '#1a1a2e',
            'bg_tertiary': '#16213e',
            'accent_cyan': '#00d4ff',
            'accent_purple': '#a371f7',
            'accent_pink': '#ff006e',
            'text_primary': '#ffffff',
            'text_secondary': '#b0b0b0',
            'success': '#06d6a0',
            'error': '#ef476f',
        }
        
        # Apply stylesheet
        stylesheet = f"""
            QMainWindow, QWidget {{
                background-color: {self.colors['bg_dark']};
                color: {self.colors['text_primary']};
            }}
            QGroupBox {{
                background-color: {self.colors['bg_secondary']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
                font-weight: bold;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 3px;
            }}
            QPushButton {{
                background-color: {self.colors['accent_cyan']};
                color: {self.colors['bg_dark']};
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: {self.colors['accent_purple']};
            }}
            QPushButton:pressed {{
                background-color: {self.colors['accent_pink']};
            }}
            QPushButton:disabled {{
                background-color: {self.colors['text_secondary']};
                color: {self.colors['bg_dark']};
            }}
            QComboBox {{
                background-color: {self.colors['bg_tertiary']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 4px;
                padding: 6px;
                font-size: 11px;
            }}
            QComboBox::drop-down {{
                border: none;
                background-color: {self.colors['accent_cyan']};
            }}
            QComboBox QAbstractItemView {{
                background-color: {self.colors['bg_tertiary']};
                color: {self.colors['text_primary']};
                selection-background-color: {self.colors['accent_cyan']};
                selection-color: {self.colors['bg_dark']};
            }}
            QTextEdit {{
                background-color: {self.colors['bg_tertiary']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 4px;
                padding: 8px;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 10px;
            }}
            QProgressBar {{
                background-color: {self.colors['bg_tertiary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 4px;
                text-align: center;
                color: {self.colors['text_primary']};
            }}
            QProgressBar::chunk {{
                background-color: {self.colors['accent_purple']};
                border-radius: 2px;
            }}
            QLabel {{
                color: {self.colors['text_primary']};
            }}
            QFrame {{
                background-color: {self.colors['bg_secondary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 8px;
            }}
        """
        
        self.setStyleSheet(stylesheet)
    
    def setup_ui(self):
        """Setup main UI layout."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)
        
        # Header
        self.create_header(main_layout)
        
        # Content area
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)
        
        # Left panel
        left_panel = self.create_left_panel()
        content_layout.addWidget(left_panel, 0)
        
        # Right panel
        right_panel = self.create_right_panel()
        content_layout.addWidget(right_panel, 1)
        
        main_layout.addLayout(content_layout, 1)
    
    def create_header(self, layout):
        """Create header section."""
        header_frame = QFrame()
        header_frame.setMaximumHeight(92)
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(20, 10, 20, 10)
        header_layout.setSpacing(16)

        logo_label = QLabel()
        logo_label.setFixedSize(72, 72)
        logo_label.setStyleSheet("border: none; background: transparent;")
        if self.logo_path.exists():
            pixmap = QPixmap(str(self.logo_path))
            if not pixmap.isNull():
                logo_label.setPixmap(pixmap.scaled(72, 72, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        header_layout.addWidget(logo_label)

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        
        title = QLabel("idanTranscribes")
        title_font = QFont("Segoe UI", 26, QFont.Weight.Bold)
        title.setFont(title_font)
        title.setStyleSheet(f"color: {self.colors['accent_cyan']};")
        text_layout.addWidget(title)
        
        subtitle = QLabel("AI-powered audio and video to text conversion")
        subtitle_font = QFont("Segoe UI", 12)
        subtitle.setFont(subtitle_font)
        subtitle.setStyleSheet(f"color: {self.colors['text_secondary']};")
        text_layout.addWidget(subtitle)

        header_layout.addLayout(text_layout)
        header_layout.addStretch()
        
        layout.addWidget(header_frame)
    
    def create_left_panel(self):
        """Create left control panel."""
        container = QWidget()
        container.setMaximumWidth(self.left_panel_width)
        container_layout = QVBoxLayout(container)
        container_layout.setContentsMargins(0, 0, 0, 0)
        
        # Create scrollable area for settings
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background-color: {self.colors['bg_dark']}; }}")
        
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(12)
        layout.setContentsMargins(5, 5, 5, 5)

        # Source input
        source_group = QGroupBox("Source")
        source_layout = QVBoxLayout(source_group)

        source_label = QLabel("Paste a video/audio link or use a local file")
        source_label.setStyleSheet(f"color: {self.colors['text_secondary']}; font-size: 9px;")
        source_layout.addWidget(source_label)

        self.source_input = QLineEdit()
        self.source_input.setPlaceholderText("Paste a video/audio URL (e.g. YouTube, Vimeo, TikTok, direct link) or drag-and-drop a file")
        self.source_input.setMinimumHeight(32)
        self.source_input.setStyleSheet(f"""
            QLineEdit {{
                background-color: {self.colors['bg_tertiary']};
                color: {self.colors['text_primary']};
                border: 1px solid {self.colors['accent_cyan']};
                border-radius: 4px;
                padding: 6px 8px;
                font-size: 10px;
            }}
        """)
        self.source_input.setToolTip("Paste an online URL link or drop a local media file here")
        source_layout.addWidget(self.source_input)

        layout.addWidget(source_group)
        
        # File selection
        file_group = QGroupBox("Media File")
        file_layout = QVBoxLayout(file_group)
        
        self.file_label = QLabel("No file selected")
        self.file_label.setStyleSheet(f"color: {self.colors['text_secondary']};")
        self.file_label.setWordWrap(True)
        file_layout.addWidget(self.file_label)
        
        browse_btn = QPushButton("Browse Files...")
        browse_btn.clicked.connect(self.browse_file)
        file_layout.addWidget(browse_btn)
        
        layout.addWidget(file_group)
        
        # Settings
        settings_group = QGroupBox("Settings")
        settings_layout = QVBoxLayout(settings_group)
        
        # Model size
        model_label = QLabel("Model Size:")
        model_label.setStyleSheet(f"color: {self.colors['accent_cyan']}; font-size: 10px; font-weight: bold;")
        model_label.setMinimumHeight(20)
        self.model_combo = QComboBox()
        self.model_combo.addItems(['tiny', 'base', 'small', 'medium', 'large'])
        self.model_combo.setCurrentText('base')
        self.model_combo.setMinimumHeight(32)
        settings_layout.addWidget(model_label)
        settings_layout.addWidget(self.model_combo)
        settings_layout.addSpacing(6)
        
        # Language
        lang_label = QLabel("Language:")
        lang_label.setStyleSheet(f"color: {self.colors['accent_cyan']}; font-size: 10px; font-weight: bold;")
        lang_label.setMinimumHeight(20)
        self.lang_combo = QComboBox()
        self.lang_combo.addItems(['auto', 'en', 'es', 'fr', 'de', 'zh', 'ja', 'ko', 'pt', 'ru'])
        self.lang_combo.setMinimumHeight(32)
        settings_layout.addWidget(lang_label)
        settings_layout.addWidget(self.lang_combo)
        settings_layout.addSpacing(6)
        
        # Output format
        format_label = QLabel("Output Format:")
        format_label.setStyleSheet(f"color: {self.colors['accent_cyan']}; font-size: 10px; font-weight: bold;")
        format_label.setMinimumHeight(20)
        self.format_combo = QComboBox()
        self.format_combo.addItems(['txt', 'json', 'vtt', 'srt'])
        self.format_combo.setMinimumHeight(32)
        settings_layout.addWidget(format_label)
        settings_layout.addWidget(self.format_combo)
        settings_layout.addSpacing(12)
        
        # Advanced options
        advanced_label = QLabel("Advanced Options:")
        advanced_label.setStyleSheet(f"color: {self.colors['accent_cyan']}; font-size: 10px; font-weight: bold;")
        advanced_label.setMinimumHeight(20)
        settings_layout.addWidget(advanced_label)
        settings_layout.addSpacing(8)
        
        self.timestamps_check = QCheckBox("Include Timestamps")
        self.timestamps_check.setChecked(True)
        self.timestamps_check.setStyleSheet(f"""
            QCheckBox {{
                color: {self.colors['text_primary']};
                padding: 8px;
                font-size: 12px;
                font-weight: 600;
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
            }}
        """)
        self.timestamps_check.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.timestamps_check.setMinimumWidth(240)
        self.timestamps_check.setToolTip("Show timestamps in the transcript output")
        settings_layout.addWidget(self.timestamps_check)
        settings_layout.addSpacing(6)
        
        self.speakers_check = QCheckBox("Detect Speakers")
        self.speakers_check.setChecked(False)
        self.speakers_check.setStyleSheet(f"""
            QCheckBox {{
                color: {self.colors['text_primary']};
                padding: 8px;
                font-size: 12px;
                font-weight: 600;
            }}
            QCheckBox::indicator:unchecked {{
                border: 1px solid {self.colors['text_secondary']};
                background: transparent;
            }}
            QCheckBox::indicator:checked {{
                border: 1px solid {self.colors['success']};
                background: {self.colors['success']};
            }}
            QCheckBox::indicator {{
                width: 18px;
                height: 18px;
            }}
        """)
        self.speakers_check.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.speakers_check.setMinimumWidth(240)
        self.speakers_check.setToolTip("Attempt speaker diarization using pyannote.audio")
        self.speakers_check.toggled.connect(self.on_speakers_toggled)
        settings_layout.addWidget(self.speakers_check)
        settings_layout.addSpacing(8)
        
        layout.addWidget(settings_group)
        layout.addStretch()
        
        scroll.setWidget(panel)
        container_layout.addWidget(scroll)
        
        # Status and controls (outside scroll area, always visible)
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout(status_group)
        status_layout.setSpacing(10)
        
        self.status_label = QLabel("Ready to transcribe")
        self.status_label.setStyleSheet(f"color: {self.colors['success']};")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.status_label.setFixedHeight(24)
        self.status_label.setWordWrap(False)
        status_layout.addWidget(self.status_label)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        status_layout.addWidget(self.progress_bar)
        
        self.time_label = QLabel("")
        self.time_label.setStyleSheet(f"color: {self.colors['text_secondary']}; font-size: 10px;")
        self.time_label.setVisible(False)
        status_layout.addWidget(self.time_label)
        
        # Buttons layout
        btn_layout = QHBoxLayout()
        
        self.transcribe_btn = QPushButton("Start Transcription")
        self.transcribe_btn.clicked.connect(self.start_transcription)
        self.transcribe_btn.setMinimumHeight(45)
        transcribe_font = QFont("Segoe UI", 12, QFont.Weight.Bold)
        self.transcribe_btn.setFont(transcribe_font)
        btn_layout.addWidget(self.transcribe_btn)
        
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.clicked.connect(self.stop_transcription)
        self.stop_btn.setMinimumHeight(45)
        self.stop_btn.setVisible(False)
        self.stop_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {self.colors['error']};
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: bold;
                font-size: 11px;
            }}
            QPushButton:hover {{
                background-color: #d63447;
            }}
        """)
        btn_layout.addWidget(self.stop_btn)
        
        status_layout.addLayout(btn_layout)
        
        container_layout.addWidget(status_group)
        
        return container
    
    def create_right_panel(self):
        """Create right output panel."""
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setSpacing(15)
        
        # Output display
        output_group = QGroupBox("Transcription Output")
        output_layout = QVBoxLayout(output_group)
        
        self.output_text = QTextEdit()
        self.output_text.setReadOnly(True)
        self.output_text.setText("Transcription output will appear here...\n\nSupported formats:\n- Audio: MP3, WAV, M4A, FLAC, OGG\n- Video: MP4, AVI, MOV, MKV, FLV")
        output_layout.addWidget(self.output_text)
        
        layout.addWidget(output_group, 1)
        
        # Action buttons
        btn_layout = QHBoxLayout()
        
        save_btn = QPushButton("Save Transcription")
        save_btn.clicked.connect(self.save_transcription)
        btn_layout.addWidget(save_btn)
        
        copy_btn = QPushButton("Copy to Clipboard")
        copy_btn.clicked.connect(self.copy_to_clipboard)
        btn_layout.addWidget(copy_btn)
        
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_output)
        btn_layout.addWidget(clear_btn)
        
        layout.addLayout(btn_layout)
        
        return panel
    
    def browse_file(self):
        """Browse and select a file."""
        filetypes = "All Media (*.mp3 *.wav *.m4a *.flac *.ogg *.mp4 *.avi *.mov *.mkv);;Audio Files (*.mp3 *.wav *.m4a *.flac *.ogg);;Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*.*)"
        
        filename, _ = QFileDialog.getOpenFileName(self, "Select Media File", "", filetypes)
        if filename:
            if hasattr(self, "source_input"):
                self.source_input.clear()
            self.load_file(filename)
    
    def load_file(self, filepath):
        """Load a file."""
        self.selected_file = filepath
        filename = Path(filepath).name
        size_mb = Path(filepath).stat().st_size / (1024*1024)
        
        self.file_label.setText(f"{filename}\n{size_mb:.1f} MB")
        self.set_status("File loaded. Ready to transcribe.", 'success')

    def get_transcription_source(self):
        """Resolve the active input source from a YouTube link or local file."""
        if hasattr(self, "source_input"):
            source_text = self.source_input.text().strip()
            if source_text:
                return source_text
        return self.selected_file

    def get_default_output_name(self, output_format):
        """Build a safe default filename for saved transcripts."""
        source = self.get_transcription_source()
        if source and isinstance(source, str) and source.startswith("http"):
            return f"youtube_transcription.{output_format}"
        if source:
            return Path(source).stem + '.' + output_format
        return f"transcription.{output_format}"
    
    def start_transcription(self):
        """Start transcription."""
        source = self.get_transcription_source()
        if not source:
            QMessageBox.warning(self, "No Source", "Please paste a video/audio link or select a file first.")
            return
        
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "In Progress", "Transcription already in progress.")
            return

        if isinstance(source, str) and source.startswith("http"):
            self.set_status("Online URL link detected. Downloading/preparing audio...", 'info')

        model_name = self.model_combo.currentText()
        speaker_token = None
        if self.speakers_check.isChecked():
            speaker_token = self.get_speaker_token()
            if not speaker_token:
                return
        
        # Disable/enable buttons
        self.transcribe_btn.setEnabled(False)
        self.stop_btn.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.time_label.setVisible(True)
        self.time_label.setText("Starting...")
        self.start_timer = QTimer()
        self.start_timer.timeout.connect(self.update_elapsed_time)
        self.elapsed_seconds = 0
        self.start_timer.start(1000)
        
        # Create and start worker
        self.selected_file = source
        self.worker = TranscriptionWorker(
            source,
            model_name,
            self.lang_combo.currentText(),
            include_timestamps=self.timestamps_check.isChecked(),
            include_speakers=self.speakers_check.isChecked(),
            speaker_token=speaker_token,
            device=self.device
        )
        self.worker.finished.connect(self.on_transcription_finished)
        self.worker.error.connect(self.on_transcription_error)
        self.worker.result_ready.connect(self.on_result_ready)
        self.worker.progress_updated.connect(self.progress_bar.setValue)
        self.worker.status_changed.connect(self.set_status)
        self.worker.time_update.connect(self.on_time_update)
        self.worker.start()
    
    def stop_transcription(self):
        """Stop the transcription process."""
        if self.worker and self.worker.isRunning():
            self.worker.stop()
            self.set_status("Stopping transcription...", 'error')
            self.stop_btn.setEnabled(False)
            self.worker.wait(2000)
    
    def on_speakers_toggled(self, checked):
        """Handle transition when Speaker Detection is checked."""
        if checked:
            if self.user_config.get("skip_speaker_warning"):
                return

            warning_message = (
                "Speaker detection adds extra processing time because the app must run diarization "
                "in addition to Whisper transcription.\n\n"
                f"Selected model: {self.model_combo.currentText()}\n"
                "If you want faster transcription, use a smaller Whisper model or disable speaker detection.\n\n"
                "Do you want to continue with speaker detection enabled?"
            )
            
            # Custom QMessageBox with a "Do not remind me again" checkbox
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("Speaker Detection Will Be Slower")
            msg_box.setText(warning_message)
            msg_box.setIcon(QMessageBox.Icon.Question)
            
            # Match application styles
            msg_box.setStyleSheet(f"""
                QMessageBox {{
                    background-color: {self.colors['bg_dark']};
                    color: {self.colors['text_primary']};
                }}
                QLabel {{
                    color: {self.colors['text_primary']};
                }}
                QPushButton {{
                    background-color: {self.colors['accent_cyan']};
                    color: {self.colors['bg_dark']};
                    font-weight: bold;
                    border-radius: 4px;
                    padding: 6px 12px;
                }}
                QCheckBox {{
                    color: {self.colors['text_secondary']};
                    margin-top: 10px;
                }}
            """)
            
            yes_btn = msg_box.addButton(QMessageBox.StandardButton.Yes)
            no_btn = msg_box.addButton(QMessageBox.StandardButton.No)
            msg_box.setDefaultButton(yes_btn)
            
            cb = QCheckBox("Do not remind me again")
            cb.setStyleSheet(f"color: {self.colors['text_secondary']}; font-size: 11px;")
            msg_box.setCheckBox(cb)
            
            msg_box.exec()
            
            if msg_box.clickedButton() == yes_btn:
                if cb.isChecked():
                    self.user_config["skip_speaker_warning"] = True
                    self.save_user_config()
            else:
                # User clicked No/Cancel, uncheck the box without triggering recursively
                self.speakers_check.blockSignals(True)
                self.speakers_check.setChecked(False)
                self.speakers_check.blockSignals(False)
    
    def on_result_ready(self, result):
        """Handle transcription result."""
        self.transcription_result = result
        self.current_rendered_text = self.render_transcription_text(result)
        self.output_text.setPlainText(self.current_rendered_text)

    def render_transcription_text(self, result):
        """Render transcription text with optional timestamps and speaker labels."""
        segments = result.get('segments', [])
        if not segments:
            return result.get('text', '')

        use_timestamps = self.timestamps_check.isChecked()
        use_speakers = self.speakers_check.isChecked()
        lines = []

        for segment in segments:
            text = segment.get('text', '').strip()
            if not text:
                continue

            parts = []
            if use_timestamps:
                start = self.format_timestamp(segment.get('start', 0.0))
                end = self.format_timestamp(segment.get('end', 0.0))
                parts.append(f"[{start} - {end}]")

            if use_speakers and segment.get('speaker'):
                parts.append(f"{segment['speaker']}:")

            parts.append(text)
            lines.append(" ".join(parts))

        return "\n".join(lines) if lines else result.get('text', '')

    @staticmethod
    def format_timestamp(seconds):
        """Format seconds as HH:MM:SS."""
        total_seconds = int(float(seconds))
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        secs = total_seconds % 60
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    
    def update_elapsed_time(self):
        """Update elapsed time display during transcription."""
        self.elapsed_seconds += 1
        mins = self.elapsed_seconds // 60
        secs = self.elapsed_seconds % 60
        self.time_label.setText(f"⏱ Elapsed: {mins}m {secs}s")
    
    def on_time_update(self, time_info):
        """Handle time update from worker."""
        self.time_label.setText(f"✓ {time_info}")
    
    def on_transcription_finished(self):
        """Handle transcription completion."""
        if self.start_timer.isActive():
            self.start_timer.stop()
        self.transcribe_btn.setEnabled(True)
        self.stop_btn.setVisible(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.elapsed_seconds = 0
    
    def on_transcription_error(self, error):
        """Handle transcription error."""
        if self.start_timer.isActive():
            self.start_timer.stop()
        self.transcribe_btn.setEnabled(True)
        self.stop_btn.setVisible(False)
        self.stop_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self.time_label.setVisible(False)
        self.elapsed_seconds = 0
        QMessageBox.critical(self, "Error", f"Transcription failed:\n{error}")
    
    def save_transcription(self):
        """Save transcription to file."""
        if not self.transcription_result:
            QMessageBox.warning(self, "No Transcription", "Please transcribe a file first.")
            return
        
        output_format = self.format_combo.currentText()
        default_name = self.get_default_output_name(output_format)
        
        filename, _ = QFileDialog.getSaveFileName(
            self, "Save Transcription", default_name,
            f"{output_format.upper()} Files (*.{output_format});;All Files (*.*)"
        )
        
        if filename:
            try:
                if output_format == 'txt' and (self.timestamps_check.isChecked() or self.speakers_check.isChecked()):
                    Path(filename).write_text(self.current_rendered_text or self.render_transcription_text(self.transcription_result), encoding='utf-8')
                else:
                    transcriber = AudioTranscriber(model_size=self.model_combo.currentText(), device=self.device)
                    transcriber.save_transcription(self.transcription_result, filename, format=output_format)
                QMessageBox.information(self, "Success", f"Saved to:\n{filename}")
            except Exception as e:
                QMessageBox.critical(self, "Save Error", str(e))
    
    def copy_to_clipboard(self):
        """Copy to clipboard."""
        if not self.transcription_result:
            QMessageBox.warning(self, "No Transcription", "Please transcribe first.")
            return
        
        text = self.current_rendered_text or self.render_transcription_text(self.transcription_result)
        clipboard = QApplication.clipboard()
        clipboard.setText(text)
        self.set_status("Copied to clipboard!", 'success')
    
    def clear_output(self):
        """Clear output."""
        self.output_text.clear()
        self.transcription_result = None
        self.current_rendered_text = ""
        self.set_status("Output cleared", 'info')
    
    def set_status(self, message, status_type='info'):
        """Update status."""
        colors = {
            'info': self.colors['accent_cyan'],
            'success': self.colors['success'],
            'error': self.colors['error'],
        }
        normalized_message = str(message).strip()
        message_lower = normalized_message.lower()

        if status_type == 'success' or 'completed successfully' in message_lower or message_lower.startswith('completed'):
            color = colors['success']
        elif status_type == 'error' or 'error' in message_lower or 'failed' in message_lower:
            color = colors['error']
        else:
            color = colors.get(status_type, self.colors['accent_cyan'])

        available_width = max(200, self.status_label.width() - 12)
        elided_message = self.status_label.fontMetrics().elidedText(
            normalized_message,
            Qt.TextElideMode.ElideRight,
            available_width,
        )
        self.status_label.setStyleSheet(f"color: {color};")
        self.status_label.setToolTip(normalized_message)
        self.status_label.setText(elided_message)
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop."""
        for url in event.mimeData().urls():
            filepath = url.toLocalFile()
            if Path(filepath).is_file():
                self.load_file(filepath)
                break


def main():
    app = QApplication(sys.argv)
    window = ModernTranscriberApp()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
