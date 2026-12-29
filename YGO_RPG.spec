# -*- mode: python ; coding: utf-8 -*-
import os

_datas = [('data/card_ids.json', 'data')]
# 本地缓存存在时一并打包，保证离线也能用全量卡池；缺失则首次运行时联网拉取
_cache = 'data/card_cache.json'
if os.path.exists(_cache):
    _datas.append((_cache, 'data'))
# 预下载的经典卡图一并打包，首次运行即带图（其余按需联网补）
if os.path.isdir('cache/cardimg'):
    _datas.append(('cache/cardimg', 'cache/cardimg'))

a = Analysis(
    ['main_new.py'],
    pathex=[],
    binaries=[],
    datas=_datas,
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
    a.binaries,
    a.datas,
    [],
    name='YGO_RPG',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

