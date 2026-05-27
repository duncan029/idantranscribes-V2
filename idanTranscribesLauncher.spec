# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['launcher_gui.py'],
    pathex=[],
    binaries=[('C:\\FFMPEG\\ffmpeg.exe', '.'), ('C:\\FFMPEG\\ffprobe.exe', '.')],
    datas=[('logo/idanTranscribes.png', 'logo')],
    hiddenimports=[],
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
    name='idanTranscribesLauncher',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['logo\\idanTranscribes.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='idanTranscribesLauncher',
)
