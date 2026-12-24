"""Opens the grown-ups' area and checks the new-version notice. Uses no microphone, no internet and no real settings."""
import os, sys, tempfile
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; os.environ['XDG_DATA_HOME'] = os.environ['APPDATA'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'app'))
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QPushButton
import core, main

app = QApplication(sys.argv); app.setQuitOnLastWindowClosed(False)
main.desktop_locks = lambda on: None; core.Mic.start = lambda self: None; core.Mic.sources = staticmethod(lambda: []); core.Speaker.play = lambda self, *a: None
opened = []; main.QDesktopServices.openUrl = lambda url: opened.append(url.toString())
s = core.Settings(); s.set_pin('1234')
k = main.Kiosk(); k.resize(1280, 800); k.show(); calls = []

def answer(v):
    def fetch():
        calls.append(v)
        if not v: raise OSError('offline')
        return v
    k.updates.fetch = fetch
def button(text): return next(b for b in k.panel.findChildren(QPushButton) if b.text() == text)

answer('99.0'); QTest.qWait(500)
assert k.locked and not calls                                   # playing: nothing goes online
k.open_panel(); QTest.qWait(300); p = k.panel
assert len(calls) == 1 and p.news.isVisible() and '99.0' in p.newst.text()
if len(sys.argv) > 1: p.grab().save(sys.argv[1] + '-words.png'); p.tabs.setCurrentIndex(3); QTest.qWait(50); p.grab().save(sys.argv[1] + '-screens.png')
button('Skip this version').click(); assert not p.news.isVisible()
k.close_panel(); k.open_panel(); QTest.qWait(100); p = k.panel
assert len(calls) == 1 and not p.news.isVisible()               # once a day, and skipped
for v, words in ((main.VERSION, 'newest version'), ('', 'Could not check'), ('99.1', '99.1 is available')):
    answer(v); p.look.click(); QTest.qWait(200); assert words in p.upd.text() and p.look.isEnabled(), p.upd.text()
p.look.click(); k.close_panel(); QTest.qWait(200)               # closed while checking
k.open_panel(); QTest.qWait(100); assert k.panel.news.isVisible()
k.panel.tell(False); k.updates.state['next'] = 0; k.reopen_panel(); n = len(calls); QTest.qWait(100); assert len(calls) == n and not k.panel.news.isVisible()
k.download(); QTest.qWait(50); assert opened == [main.DOWNLOAD_PAGE] and not k.isVisible()
print('OK: the notice works'); sys.stdout.flush(); os._exit(0)
