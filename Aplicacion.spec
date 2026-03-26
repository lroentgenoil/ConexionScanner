# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = ['eventlet.hubs.epolls', 
                    'eventlet.hubs.kqueue', 
                    'eventlet.hubs.selects', 
                    'dns', 
                    'dns.dnssec',
                    'dns.e164',
                    'dns.hash',
                    'dns.namedict',
                    'dns.tsigkeyring',
                    'dns.update',
                    'dns.version',
                    'dns.zone',
                    'dns.versioned',
                    'engineio.async_drivers.eventlet',
                    'socketserver',
                    'http.server',
					'socketio',
					'engineio',
					]
tmp_ret = collect_all('pyzbar')
datas += tmp_ret[0]; binaries += tmp_ret[1]; hiddenimports += tmp_ret[2]
datas.append(('assets/icon.ico', 'assets'))

a = Analysis(
    ['ConexionScaner.py'],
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
    a.binaries,
    a.datas,
    [],
    name='ConexionScaner',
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
    icon='assets/icon.ico',
)
