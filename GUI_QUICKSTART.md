# GUI Quick Reference

## Start the GUI

```bash
# Option 1: Use launcher (choose interface)
python launcher_gui.py

# Option 2: Start Tkinter directly (recommended)
python transcriber_gui.py

# Option 3: Start PyQt6 (if installed)
python transcriber_gui_qt.py
```

## First Time Setup

### For Tkinter GUI (Recommended)
```bash
# All dependencies should already be installed
python transcriber_gui.py
```

### For PyQt6 GUI (Optional)
```bash
pip install PyQt6
python transcriber_gui_qt.py
```

## How to Use

1. **Select File**: Click "Browse Files" or drag-drop
2. **Choose Settings**:
   - Model Size: Start with `base` (balanced)
   - Language: `auto` for auto-detection
   - Format: `txt` for plain text
3. **Transcribe**: Click "Start Transcription"
4. **Review**: See output in preview panel
5. **Save/Copy**: Save as file or copy to clipboard

## Model Recommendations

| Use Case | Model | Speed | Accuracy |
|----------|-------|-------|----------|
| Quick test | tiny | Fastest | Good |
| **Default** | **base** | **Fast** | **Good** |
| Better quality | small | Medium | Better |
| Professional | medium | Slow | Very good |
| Maximum accuracy | large | Slowest | Best |

## Keyboard Tips

- **Tab**: Move between controls
- **Space/Enter**: Activate buttons
- **Ctrl+S**: Save (PyQt6)
- **Ctrl+C**: Copy (PyQt6)

## Output Formats

| Format | Use | Example |
|--------|-----|---------|
| TXT | Plain text | Default, easy to read |
| JSON | Data analysis | Includes timing, metadata |
| VTT | Video subtitles | WebVTT format with timestamps |
| SRT | Movie subtitles | Standard subtitle format |

## Supported Media

**Audio**: MP3, WAV, M4A, FLAC, OGG, WMA
**Video**: MP4, AVI, MOV, MKV, FLV, WMV, WEBM

## Troubleshooting

| Issue | Solution |
|-------|----------|
| GUI won't start | `python -c "import tkinter; print('OK')"` |
| No file browser | Update Python/tkinter |
| Slow transcription | Use smaller model (tiny/base) |
| GPU not used | Install CUDA/cuDNN separately |

## Pro Tips

✓ Use **base model** by default - great balance
✓ Set **language** if known - faster processing
✓ Start with **small files** to test
✓ Keep **FFmpeg updated**
✓ Use **GPU** for 5-10x speed boost

---

**Need help?** See GUI_GUIDE.md for detailed documentation.
