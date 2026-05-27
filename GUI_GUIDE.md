# Transcriber Pro - GUI Applications

## Overview

Two modern GUI applications for the Transcriber Pro transcription tool:

1. **Modern Tkinter GUI** - Lightweight, built-in Python support
2. **Premium PyQt6 GUI** - Advanced features, professional design

## Installation

### For Tkinter GUI (Recommended for most users)

No additional installation needed! Tkinter comes with Python.

```bash
python transcriber_gui.py
```

### For PyQt6 GUI (Advanced features)

```bash
pip install PyQt6
python transcriber_gui_qt.py
```

Or use the launcher to choose:

```bash
python launcher_gui.py
```

## Features

### Modern Tkinter GUI (`transcriber_gui.py`)

✅ **Key Features:**
- Clean, futuristic dark theme
- Drag-and-drop file support (optional tkinterdnd2)
- Real-time progress indicator
- Live transcription preview
- Multiple export formats (TXT, JSON, VTT, SRT)
- Model size selection (tiny to large)
- Language selection with auto-detection
- Copy to clipboard functionality
- Responsive design

**HCI Principles Applied:**
- Color-coded status messages (cyan for ready, error colors for issues)
- Clear visual hierarchy with modern spacing
- Intuitive control grouping
- Non-blocking UI with background processing
- Smooth progress feedback

### Premium PyQt6 GUI (`transcriber_gui_qt.py`)

✅ **Advanced Features:**
- Modern glassmorphism-inspired design
- Drag-and-drop native support
- Threaded transcription (non-blocking)
- Professional gradient colors
- Advanced status indicators
- Smooth animations and transitions
- Comprehensive error handling
- System integration

**HCI Principles Applied:**
- Accessibility: High contrast colors, readable fonts
- Consistency: Unified design language throughout
- Feedback: Real-time status updates and animations
- Efficiency: Keyboard shortcuts, smart defaults
- Aesthetics: Professional, modern appearance

## Usage

### Tkinter GUI

1. Launch the application:
   ```bash
   python transcriber_gui.py
   ```

2. **Select Media File:**
   - Click "Browse Files" or drag-drop a file
   - Supported: MP3, WAV, M4A, FLAC, OGG, MP4, AVI, MOV, MKV, etc.

3. **Configure Settings:**
   - **Model Size**: 
     - `tiny`: Fastest (39MB)
     - `base`: Balanced (default, 140MB)
     - `small`: Better accuracy (244MB)
     - `medium`: Very good (769MB)
     - `large`: Best accuracy (1.5GB)
   
   - **Language**: 
     - `auto`: Auto-detect (default)
     - `en`, `es`, `fr`, `de`, `zh`, `ja`, `ko`, etc.
   
   - **Output Format**:
     - `txt`: Plain text
     - `json`: Structured data with metadata
     - `vtt`: WebVTT with timestamps
     - `srt`: Subtitle format

4. **Start Transcription:**
   - Click "Start Transcription"
   - Watch the progress bar
   - View preview in real-time

5. **Save or Copy:**
   - **Save Transcription**: Export to file
   - **Copy to Clipboard**: Paste anywhere

### PyQt6 GUI

Similar workflow with additional features:

- **Drag & Drop**: Drop files directly on the window
- **Live Status**: Real-time updates with color coding
- **Advanced Progress**: Visual progress indicator
- **Persistent Settings**: Remembers your preferences
- **Keyboard Shortcuts**: Alt+S to save, etc.

## Design Principles Applied

### Visual Hierarchy
- Large, bold headings (28pt for title)
- Grouped controls in clearly labeled sections
- Consistent spacing and alignment

### Color Psychology
- **Cyan (#00d4ff)**: Primary actions, readiness
- **Purple (#a371f7)**: Hover states, secondary actions
- **Pink (#ff006e)**: Active/pressed states
- **Green (#06d6a0)**: Success messages
- **Red (#ef476f)**: Errors, warnings
- **Dark backgrounds**: Reduced eye strain

### Typography
- **Segoe UI 28pt**: Main title
- **Segoe UI 12pt**: Section headers
- **Segoe UI 11pt**: Body text
- **Consolas 10pt**: Code/transcription text

### User Feedback
- Status messages with context-appropriate colors
- Progress bar with animation
- File size display
- Language detection feedback
- Real-time transcription preview

## Keyboard Shortcuts

### Tkinter GUI
- `Tab`: Navigate between controls
- `Space`: Activate focused button
- `Ctrl+O`: Browse files (with custom binding)

### PyQt6 GUI
- `Tab`: Navigate controls
- `Enter`: Start transcription
- `Ctrl+S`: Save transcription
- `Ctrl+C`: Copy to clipboard

## Troubleshooting

### GUI Won't Start

**Tkinter:**
```bash
python -m tkinter  # Test tkinter installation
```

**PyQt6:**
```bash
python -m PyQt6.examples.showevent  # Test PyQt6
```

### GUI Appears Broken/Unstyled

- Update tkinter/PyQt6:
  ```bash
  pip install --upgrade PyQt6
  ```

### Drag-Drop Not Working

**Tkinter**: Install optional package:
```bash
pip install tkinterdnd2
```

### Performance Issues

1. Use smaller model: `tiny` or `base`
2. Use CPU instead of GPU (if configured)
3. Close background applications
4. Increase system RAM allocation

## Comparison: Tkinter vs PyQt6

| Feature | Tkinter | PyQt6 |
|---------|---------|-------|
| Installation | Built-in | pip install PyQt6 |
| File Size | ~2KB GUI | ~10KB GUI |
| Drag-Drop | Optional | Native |
| Performance | Fast | Slightly slower |
| Modern Look | Good | Excellent |
| Customization | Limited | Extensive |
| Learning Curve | Easy | Moderate |
| **Recommended For** | **General users** | **Advanced users** |

## Advanced Usage

### Using as Python Module

```python
from transcriber_gui import ModernButton, TranscriberGUI
import tkinter as tk

# Create window
root = tk.Tk()

# Use the GUI class
app = TranscriberGUI(root)

# Customize if needed
app.model_var.set('large')

root.mainloop()
```

### Extending the GUI

Add custom buttons:
```python
custom_btn = ModernButton(
    parent_frame,
    text="Custom Action",
    command=my_function,
    width=200,
    height=40
)
custom_btn.pack()
```

## System Requirements

- **Python 3.8+**
- **RAM**: 2GB minimum, 4GB+ recommended
- **GPU**: Optional, for faster processing
- **Screen**: 1024x768 minimum, 1400x900+ recommended

## Performance Tips

1. **For Speed**: Use `tiny` model
2. **For Accuracy**: Use `large` model with GPU
3. **Batch Processing**: Use CLI for multiple files
4. **GPU Support**: Install CUDA for 5-10x speedup

## File Organization

```
obDA/
├── transcriber.py                 # Core logic
├── transcriber_gui.py             # Tkinter GUI (recommended)
├── transcriber_gui_qt.py          # PyQt6 GUI (advanced)
├── launcher_gui.py                # Launcher
├── batch_transcriber.py           # Batch processing
├── requirements.txt               # Core dependencies
├── requirements_gui.txt           # GUI dependencies
└── transcription.txt              # Sample output
```

## Support & Issues

### Common Issues

**"Model not found"**
- First run downloads model (~140MB)
- Ensure internet connection
- Check disk space

**"File not supported"**
- Use supported audio/video formats
- Check file isn't corrupted

**"Transcription is slow"**
- Use smaller model (`tiny`, `base`)
- Enable GPU if available
- Close other applications

## License

MIT License - See transcriber.py for details

---

**Enjoy professional-grade transcription with a modern, intuitive interface!** 🚀
