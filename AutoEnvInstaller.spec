# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['auto_env_installer.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['pipreqsnb', 'pipreqsnb.pipreqsnb', 'tkinter', 'tkinter.filedialog', 'tkinter.ttk', 'tkinter.scrolledtext', 'pathlib', 'ast', 'queue', 'threading', 'tempfile', 'shutil', 'subprocess', 'venv', 'ntpath', 'posixpath', 'win32api', 'win32con', 'win32process'],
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
    a.binaries,
    a.datas,
    [],
    name='AutoEnvInstaller',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
