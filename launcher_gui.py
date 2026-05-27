"""
Transcriber GUI Launcher - start the packaged PyQt6 app when available.
"""

import subprocess
import sys
from pathlib import Path


def _find_gui_executable():
    launcher_dir = Path(sys.executable).resolve().parent
    candidates = []

    if getattr(sys, "frozen", False):
        candidates.extend([
            launcher_dir.parent / "gui" / "idanTranscribes.exe",
            launcher_dir.parent / "idanTranscribes" / "idanTranscribes.exe",
            launcher_dir / "idanTranscribes.exe",
        ])

    candidates.append(Path(__file__).resolve().parent / "transcriber_gui_qt.py")

    for candidate in candidates:
        if candidate.exists():
            return candidate

    return None


def launch_gui_app():
    gui_target = _find_gui_executable()

    if gui_target is None:
        raise FileNotFoundError("Unable to locate the idanTranscribes GUI executable")

    if gui_target.suffix.lower() == '.exe':
        subprocess.Popen([str(gui_target)], cwd=str(gui_target.parent))
        return

    subprocess.Popen([sys.executable, str(gui_target)], cwd=str(gui_target.parent))


def main():
    print("Launching idanTranscribes...")
    launch_gui_app()


if __name__ == '__main__':
    main()
