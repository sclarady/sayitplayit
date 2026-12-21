# PyInstaller recipe for the Windows build. Run from the project folder:  pyinstaller packaging/windows/sayitplayit.spec
import os
root = os.path.abspath('.')
a = Analysis([os.path.join(root, 'app', 'main.py')], pathex=[os.path.join(root, 'app')],
             datas=[(os.path.join(root, 'app', 'assets'), 'assets')],
             hiddenimports=['PyQt5.QtMultimedia', 'PyQt5.sip'],
             excludes=['tkinter', 'PyQt5.QtWebEngineWidgets', 'PyQt5.QtWebEngineCore', 'PyQt5.QtQml', 'PyQt5.QtQuick', 'PyQt5.QtSql', 'PyQt5.QtTest', 'PyQt5.QtBluetooth', 'PyQt5.QtLocation'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='SayItPlayIt', console=False,
          icon=os.path.join(root, 'packaging', 'windows', 'sayitplayit.ico'), version=None)
coll = COLLECT(exe, a.binaries, a.datas, name='SayItPlayIt')
