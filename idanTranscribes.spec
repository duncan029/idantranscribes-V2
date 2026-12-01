# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
import shutil
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = []

qt_ret = collect_all("PyQt6")
datas += qt_ret[0]
binaries += qt_ret[1]
hiddenimports += qt_ret[2]

icon_png = Path("assets/icon.png")
if icon_png.exists():
    datas.append((str(icon_png), "assets"))

ffmpeg_path = shutil.which("ffmpeg")
if ffmpeg_path:
    binaries.append((ffmpeg_path, "."))
    ffprobe_path = Path(ffmpeg_path).with_name("ffprobe.exe")
    if ffprobe_path.exists():
        binaries.append((str(ffprobe_path), "."))

icon_ico = Path("assets/icon.ico")

a = Analysis(
    ["gui.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="idanTranscribes",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(icon_ico)] if icon_ico.exists() else None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="idanTranscribes",
)
