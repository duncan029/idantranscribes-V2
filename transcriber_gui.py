"""
Modern GUI Transcriber Application
Features: Drag-and-drop, real-time progress, multiple formats, dark theme
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import os
import threading
from pathlib import Path
import json
from datetime import datetime
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from transcriber import AudioTranscriber


class ModernButton(tk.Canvas):
    """Custom modern button with hover effects."""
    
    def __init__(self, parent, text, command, width=180, height=45, **kwargs):
        super().__init__(
            parent, width=width, height=height,
            bg='#1e1e2e', highlightthickness=0
        )
        self.command = command
        self.text = text
        self.config(**kwargs)
        
        # Colors
        self.normal_color = '#00d4ff'
        self.hover_color = '#00f0ff'
        self.click_color = '#0099cc'
        self.current_color = self.normal_color
        
        # Draw button
        self.rect = self.create_rounded_rectangle(
            2, 2, width-2, height-2,
            fill=self.normal_color, outline='#00d4ff', width=2
        )
        self.text_obj = self.create_text(
            width//2, height//2, text=text,
            font=('Segoe UI', 11, 'bold'), fill='#1e1e2e'
        )
        
        # Bindings
        self.bind('<Enter>', self.on_enter)
        self.bind('<Leave>', self.on_leave)
        self.bind('<Button-1>', self.on_click)
        self.bind('<ButtonRelease-1>', self.on_release)
    
    def create_rounded_rectangle(self, x1, y1, x2, y2, **kwargs):
        radius = 10
        points = [
            x1+radius, y1,
            x1+radius, y1,
            x2-radius, y1,
            x2-radius, y1,
            x2, y1,
            x2, y1+radius,
            x2, y1+radius,
            x2, y2-radius,
            x2, y2-radius,
            x2, y2,
            x2-radius, y2,
            x2-radius, y2,
            x1+radius, y2,
            x1+radius, y2,
            x1, y2,
            x1, y2-radius,
            x1, y2-radius,
            x1, y1+radius,
            x1, y1+radius,
            x1, y1
        ]
        return self.create_polygon(points, **kwargs, smooth=True)
    
    def on_enter(self, e):
        self.itemconfig(self.rect, fill=self.hover_color, outline=self.hover_color)
    
    def on_leave(self, e):
        self.itemconfig(self.rect, fill=self.normal_color, outline=self.normal_color)
    
    def on_click(self, e):
        self.itemconfig(self.rect, fill=self.click_color, outline=self.click_color)
    
    def on_release(self, e):
        self.itemconfig(self.rect, fill=self.hover_color, outline=self.hover_color)
        if self.command:
            self.command()


class TranscriberGUI:
    """Modern GUI for the transcriber application."""
    
    def __init__(self, root):
        self.root = root
        self.root.title("Transcriber Pro - Modern Audio/Video Transcription")
        self.root.configure(bg='#1e1e2e')
        
        # Configuration
        self.selected_file = None
        self.transcriber = None
        self.is_transcribing = False
        self.transcription_result = None
        self.window_width = 0
        self.window_height = 0
        self.left_panel_width = 0
        
        # Setup UI
        self.setup_styles()
        self.configure_responsive_window()
        self.setup_ui()
        self.setup_drag_drop()
        
        # Center window
        self.root.after(100, self.center_window)

    def clamp(self, value, minimum, maximum):
        """Clamp a numeric value to a range."""
        return max(minimum, min(value, maximum))

    def configure_responsive_window(self):
        """Size the window relative to the current screen."""
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()

        self.window_width = self.clamp(int(screen_width * 0.84), 860, 1180)
        self.window_height = self.clamp(int(screen_height * 0.86), 620, 780)
        self.left_panel_width = self.clamp(int(self.window_width * 0.30), 260, 320)

        self.root.geometry(f"{self.window_width}x{self.window_height}")
        self.root.minsize(820, 600)
        self.root.resizable(True, True)
    
    def center_window(self):
        """Center window on screen."""
        self.root.update_idletasks()
        width = min(self.root.winfo_width(), self.root.winfo_screenwidth() - 40)
        height = min(self.root.winfo_height(), self.root.winfo_screenheight() - 80)
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')
    
    def setup_styles(self):
        """Setup custom tkinter styles."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Colors
        self.bg_dark = '#1e1e2e'
        self.bg_secondary = '#2d2d44'
        self.accent_cyan = '#00d4ff'
        self.accent_purple = '#a371f7'
        self.text_primary = '#ffffff'
        self.text_secondary = '#b0b0b0'
        
        # Configure styles
        self.style.configure('TFrame', background=self.bg_dark)
        self.style.configure('TLabel', background=self.bg_dark, foreground=self.text_primary)
        self.style.configure('Title.TLabel', font=('Segoe UI', 24, 'bold'), foreground=self.accent_cyan)
        self.style.configure('Subtitle.TLabel', font=('Segoe UI', 11), foreground=self.text_secondary)
        self.style.configure('Header.TLabel', font=('Segoe UI', 12, 'bold'), foreground=self.accent_cyan)
        
        self.style.configure('TCombobox', fieldbackground=self.bg_secondary, background=self.bg_secondary)
        self.style.map('TCombobox', fieldbackground=[('readonly', self.bg_secondary)])
    
    def setup_ui(self):
        """Setup the main UI layout."""
        # Header
        self.create_header()
        
        # Main container
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Left panel (Input and options)
        left_panel = ttk.Frame(main_container)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, expand=False, padx=(0, 16))
        
        self.create_input_panel(left_panel)
        self.create_options_panel(left_panel)
        self.create_control_panel(left_panel)
        
        # Right panel (Output preview)
        right_panel = ttk.Frame(main_container)
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        self.create_output_panel(right_panel)
    
    def create_header(self):
        """Create the header section."""
        header = ttk.Frame(self.root)
        header.pack(fill=tk.X, padx=20, pady=(20, 10))
        
        title = ttk.Label(header, text="Transcriber Pro", style='Title.TLabel')
        title.pack(anchor=tk.W)
        
        subtitle = ttk.Label(
            header, text="Convert audio and video to text with AI-powered accuracy",
            style='Subtitle.TLabel'
        )
        subtitle.pack(anchor=tk.W)
    
    def create_input_panel(self, parent):
        """Create file input panel with drag-and-drop."""
        panel = tk.Frame(parent, bg=self.bg_secondary, relief=tk.FLAT)
        panel.pack(fill=tk.X, pady=(0, 20))
        panel.configure(width=self.left_panel_width)
        
        # Title
        title = ttk.Label(panel, text="Select Media File", style='Header.TLabel')
        title.pack(padx=15, pady=(15, 10))
        
        # Drag-drop area
        self.drop_area = tk.Frame(
            panel, bg=self.bg_dark, height=150, cursor='hand2'
        )
        self.drop_area.pack(fill=tk.BOTH, padx=15, pady=10)
        self.drop_area.pack_propagate(False)
        
        drop_label = ttk.Label(
            self.drop_area,
            text="Drag & Drop your file here\n\nor click to browse",
            style='Subtitle.TLabel', justify=tk.CENTER
        )
        drop_label.pack(expand=True)
        
        # Bind drag-drop events
        self.drop_area.bind('<Button-1>', lambda e: self.browse_file())
        
        # File info label
        self.file_label = ttk.Label(panel, text="No file selected", style='Subtitle.TLabel')
        self.file_label.pack(padx=15, pady=(0, 15))
        
        # Browse button
        browse_btn = ModernButton(
            panel, "Browse Files",
            command=self.browse_file,
            width=self.left_panel_width - 20, height=40
        )
        browse_btn.pack(padx=15, pady=(0, 15))
    
    def create_options_panel(self, parent):
        """Create options panel."""
        panel = tk.Frame(parent, bg=self.bg_secondary)
        panel.pack(fill=tk.X, pady=(0, 20))
        
        title = ttk.Label(panel, text="Settings", style='Header.TLabel')
        title.pack(padx=15, pady=(15, 10))
        
        # Model selection
        model_frame = ttk.Frame(panel)
        model_frame.pack(fill=tk.X, padx=15, pady=5)
        
        ttk.Label(model_frame, text="Model Size:", style='Subtitle.TLabel').pack(anchor=tk.W)
        self.model_var = tk.StringVar(value='base')
        models = ['tiny', 'base', 'small', 'medium', 'large']
        model_combo = ttk.Combobox(
            model_frame, textvariable=self.model_var,
            values=models, state='readonly', width=20
        )
        model_combo.pack(fill=tk.X, pady=(5, 0))
        
        # Language selection
        lang_frame = ttk.Frame(panel)
        lang_frame.pack(fill=tk.X, padx=15, pady=10)
        
        ttk.Label(lang_frame, text="Language:", style='Subtitle.TLabel').pack(anchor=tk.W)
        self.lang_var = tk.StringVar(value='auto')
        languages = ['auto', 'en', 'es', 'fr', 'de', 'zh', 'ja', 'ko']
        lang_combo = ttk.Combobox(
            lang_frame, textvariable=self.lang_var,
            values=languages, state='readonly', width=20
        )
        lang_combo.pack(fill=tk.X, pady=(5, 0))
        
        # Output format
        format_frame = ttk.Frame(panel)
        format_frame.pack(fill=tk.X, padx=15, pady=10)
        
        ttk.Label(format_frame, text="Output Format:", style='Subtitle.TLabel').pack(anchor=tk.W)
        self.format_var = tk.StringVar(value='txt')
        formats = ['txt', 'json', 'vtt', 'srt']
        format_combo = ttk.Combobox(
            format_frame, textvariable=self.format_var,
            values=formats, state='readonly', width=20
        )
        format_combo.pack(fill=tk.X, pady=(5, 15))
    
    def create_control_panel(self, parent):
        """Create transcription control panel."""
        panel = tk.Frame(parent, bg=self.bg_secondary)
        panel.pack(fill=tk.X)
        
        title = ttk.Label(panel, text="Status", style='Header.TLabel')
        title.pack(padx=15, pady=(15, 10))
        
        # Status label
        self.status_label = ttk.Label(
            panel, text="Ready", style='Subtitle.TLabel'
        )
        self.status_label.pack(padx=15, pady=(0, 10))
        
        # Progress bar
        self.progress = ttk.Progressbar(
            panel, length=320, mode='determinate', maximum=100
        )
        self.progress.pack(padx=15, pady=(0, 15), fill=tk.X)
        
        # Buttons
        btn_frame = ttk.Frame(panel)
        btn_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        self.transcribe_btn = ModernButton(
            btn_frame, "Start Transcription",
            command=self.start_transcription,
            width=self.left_panel_width - 10, height=45
        )
        self.transcribe_btn.pack()
    
    def create_output_panel(self, parent):
        """Create output display panel."""
        panel = tk.Frame(parent, bg=self.bg_secondary)
        panel.pack(fill=tk.BOTH, expand=True)
        
        title = ttk.Label(panel, text="Transcription Preview", style='Header.TLabel')
        title.pack(padx=15, pady=(15, 10), anchor=tk.W)
        
        # Text display
        self.output_text = scrolledtext.ScrolledText(
            panel, bg=self.bg_dark, fg=self.text_primary,
            font=('Consolas', 10), wrap=tk.WORD,
            insertbackground=self.accent_cyan, relief=tk.FLAT
        )
        self.output_text.pack(fill=tk.BOTH, expand=True, padx=15, pady=(0, 15))
        self.output_text.insert(tk.END, "Transcription output will appear here...")
        self.output_text.config(state=tk.DISABLED)
        
        # Action buttons
        btn_frame = ttk.Frame(panel)
        btn_frame.pack(fill=tk.X, padx=15, pady=(0, 15))
        
        self.save_btn = ModernButton(
            btn_frame, "Save Transcription",
            command=self.save_transcription,
            width=150, height=40
        )
        self.save_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.copy_btn = ModernButton(
            btn_frame, "Copy to Clipboard",
            command=self.copy_to_clipboard,
            width=150, height=40
        )
        self.copy_btn.pack(side=tk.LEFT)
    
    def setup_drag_drop(self):
        """Setup drag and drop functionality."""
        try:
            from tkinterdnd2 import DND_FILES, DND_TEXT
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self.on_drop)
        except ImportError:
            pass  # tkinterdnd2 not installed, fall back to browse
    
    def on_drop(self, event):
        """Handle file drop."""
        files = self.root.tk.splitlist(event.data)
        if files:
            file_path = files[0].strip('{}')
            if file_path:
                self.load_file(file_path)
    
    def browse_file(self):
        """Browse and select a file."""
        filetypes = (
            ("All Media", "*.mp3 *.wav *.m4a *.flac *.ogg *.mp4 *.avi *.mov *.mkv"),
            ("Audio Files", "*.mp3 *.wav *.m4a *.flac *.ogg"),
            ("Video Files", "*.mp4 *.avi *.mov *.mkv *.flv *.wmv"),
            ("All Files", "*.*")
        )
        
        filename = filedialog.askopenfilename(filetypes=filetypes)
        if filename:
            self.load_file(filename)
    
    def load_file(self, filepath):
        """Load a file."""
        self.selected_file = filepath
        filename = Path(filepath).name
        size_mb = Path(filepath).stat().st_size / (1024*1024)
        
        self.file_label.config(text=f"{filename}\n{size_mb:.1f} MB")
        self.update_status("File loaded. Ready to transcribe.", 'info')
    
    def start_transcription(self):
        """Start transcription process."""
        if not self.selected_file:
            messagebox.showwarning("No File", "Please select a file first.")
            return
        
        if self.is_transcribing:
            messagebox.showinfo("Processing", "Transcription already in progress.")
            return
        
        # Run transcription in background thread
        thread = threading.Thread(target=self.transcribe_worker)
        thread.daemon = True
        thread.start()
    
    def transcribe_worker(self):
        """Background worker for transcription."""
        self.is_transcribing = True

        def update_progress(progress_value):
            progress_value = max(0, min(100, int(progress_value)))
            self.root.after(0, lambda value=progress_value: self.progress.configure(value=value))
        
        try:
            self.update_status("Loading model...", 'info')
            self.root.after(0, lambda: self.progress.configure(value=0))
            
            # Initialize transcriber
            lang = None if self.lang_var.get() == 'auto' else self.lang_var.get()
            self.transcriber = AudioTranscriber(
                model_size=self.model_var.get(),
                language=lang
            )
            
            self.update_status("Transcribing...", 'info')
            
            # Transcribe
            result = self.transcriber.transcribe(
                self.selected_file,
                progress_callback=update_progress
            )
            self.transcription_result = result
            
            # Update UI
            self.root.after(0, self.update_output, result)
            self.root.after(0, lambda: self.progress.configure(value=100))
            self.update_status("Transcription complete!", 'success')
            
        except Exception as e:
            self.root.after(0, lambda: self.progress.configure(value=0))
            self.update_status(f"Error: {str(e)}", 'error')
            messagebox.showerror("Transcription Error", str(e))
        
        finally:
            self.is_transcribing = False
    
    def update_status(self, message, status_type='info'):
        """Update status label."""
        self.root.after(0, lambda: self.status_label.config(text=message))
    
    def update_output(self, result):
        """Update output text display."""
        self.output_text.config(state=tk.NORMAL)
        self.output_text.delete(1.0, tk.END)
        self.output_text.insert(tk.END, result.get('text', ''))
        self.output_text.config(state=tk.DISABLED)
    
    def save_transcription(self):
        """Save transcription to file."""
        if not self.transcription_result:
            messagebox.showwarning("No Transcription", "Please transcribe a file first.")
            return
        
        output_format = self.format_var.get()
        default_name = Path(self.selected_file).stem + '.' + output_format
        
        filename = filedialog.asksaveasfilename(
            defaultextension=f".{output_format}",
            filetypes=[(f"{output_format.upper()} files", f"*.{output_format}"), ("All files", "*.*")],
            initialfile=default_name
        )
        
        if filename:
            try:
                self.transcriber.save_transcription(
                    self.transcription_result,
                    filename,
                    format=output_format
                )
                messagebox.showinfo("Success", f"Transcription saved to:\n{filename}")
            except Exception as e:
                messagebox.showerror("Save Error", str(e))
    
    def copy_to_clipboard(self):
        """Copy transcription to clipboard."""
        if not self.transcription_result:
            messagebox.showwarning("No Transcription", "Please transcribe a file first.")
            return
        
        text = self.transcription_result.get('text', '')
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        messagebox.showinfo("Copied", "Transcription copied to clipboard!")


def main():
    root = tk.Tk()
    app = TranscriberGUI(root)
    root.mainloop()


if __name__ == '__main__':
    main()
