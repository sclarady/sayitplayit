#!/usr/bin/env python3
"""Say It Play It - talking games that stay on one screen until a grown-up types the PIN."""
import os, random, re, sys, time
if sys.platform.startswith('linux') and os.environ.get('DISPLAY') and 'QT_QPA_PLATFORM' not in os.environ:
    os.environ['QT_QPA_PLATFORM'] = 'xcb'       # lets us place windows on exact monitors, on Wayland too
from PyQt5.QtCore import QDir, QLockFile, QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PyQt5.QtGui import QColor, QCursor, QDesktopServices, QFontDatabase, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap
from PyQt5.QtWidgets import (QApplication, QCheckBox, QComboBox, QFileDialog, QGridLayout, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
    QLineEdit, QMessageBox, QProgressBar, QPushButton, QSlider, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)
import core, games, mouth
from core import Mic, Settings, Speaker, voice_file
from games import H, INK, NOTE, W, box, dot, draw_mouth, foam, font, gear, pic, text
import update_now
from updates import PAGE as DOWNLOAD_PAGE, Updates
from words import GAMES, PHRASES

VERSION = '1.6.3'
NAME = 'Say It Play It'


class WindowsKeys:
    """Windows: catch the Windows key, Alt+Tab, Alt+Esc, Ctrl+Esc, Ctrl+Shift+Esc and Alt+F4 before Windows acts on them.
    Ctrl+Alt+Del and Windows+L can never be caught by any app."""
    hook = proc = None

    @classmethod
    def set(cls, on):
        import ctypes
        from ctypes import wintypes
        user32, kernel32 = ctypes.WinDLL('user32', use_last_error=True), ctypes.WinDLL('kernel32', use_last_error=True)
        LRESULT = ctypes.c_ssize_t
        HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]; user32.SetWindowsHookExW.restype = wintypes.HHOOK
        user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]; user32.CallNextHookEx.restype = LRESULT
        user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]; user32.GetAsyncKeyState.argtypes = [ctypes.c_int]; user32.GetAsyncKeyState.restype = ctypes.c_short
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]; kernel32.GetModuleHandleW.restype = wintypes.HMODULE
        kernel32.SetThreadExecutionState.argtypes = [wintypes.DWORD]; kernel32.SetThreadExecutionState.restype = wintypes.DWORD

        class KEY(ctypes.Structure):
            _fields_ = [('vk', wintypes.DWORD), ('scan', wintypes.DWORD), ('flags', wintypes.DWORD), ('time', wintypes.DWORD), ('extra', ctypes.c_size_t)]

        def down(vk): return user32.GetAsyncKeyState(vk) & 0x8000

        def caught(code, wparam, lparam):
            if code == 0:
                k = ctypes.cast(lparam, ctypes.POINTER(KEY)).contents; alt = k.flags & 0x20
                if (k.vk in (0x5B, 0x5C, 0x5D)                          # Windows keys, menu key
                        or (alt and k.vk in (0x09, 0x1B, 0x73, 0x20))   # Alt+Tab, Alt+Esc, Alt+F4, Alt+Space
                        or (k.vk == 0x1B and down(0x11))):              # Ctrl+Esc, Ctrl+Shift+Esc
                    return 1
            return user32.CallNextHookEx(None, code, wparam, lparam)

        if on and not cls.hook:
            cls.proc = HOOKPROC(caught)                                 # kept, or Python would free it while Windows still calls it
            cls.hook = user32.SetWindowsHookExW(13, cls.proc, kernel32.GetModuleHandleW(None), 0)
            kernel32.SetThreadExecutionState(0x80000003)               # keep the screen on and the PC awake
        elif not on and cls.hook:
            user32.UnhookWindowsHookEx(cls.hook); cls.hook = cls.proc = None
            kernel32.SetThreadExecutionState(0x80000000)


def desktop_locks(on):
    """Ask the desktop to pause its shortcuts, pop-ups and screen blanking while a child is playing."""
    if sys.platform == 'win32':
        try: WindowsKeys.set(on)
        except Exception as e: print('windows keys:', e, file=sys.stderr)
        return
    try:
        from PyQt5.QtDBus import QDBusConnection, QDBusMessage
        bus = QDBusConnection.sessionBus()
        if not bus.isConnected(): return
        def call(svc, path, iface, fn, *a):
            m = QDBusMessage.createMethodCall(svc, path, iface, fn); m.setAutoStartService(False); m.setArguments(list(a)); bus.call(m, timeout=800)
        call('org.kde.kglobalaccel', '/kglobalaccel', 'org.kde.KGlobalAccel', 'blockGlobalShortcuts', bool(on))
        if on:
            call('org.freedesktop.ScreenSaver', '/ScreenSaver', 'org.freedesktop.ScreenSaver', 'Inhibit', 'sayitplayit', 'A child is playing')
            call('org.freedesktop.Notifications', '/org/freedesktop/Notifications', 'org.freedesktop.Notifications', 'Inhibit', 'sayitplayit', 'A child is playing', {})
    except Exception as e: print('desktop locks:', e, file=sys.stderr)


class Stage(QWidget):
    """Draws menu and games in a 1600 x 900 space, scaled to any monitor."""
    def __init__(self, kiosk):
        super().__init__(kiosk); self.k = kiosk; self.s = kiosk.s; self.setMouseTracking(True)
        self.mode, self.game, self.clock, self.bg, self.bgkey = 'menu', None, 0.0, None, None
        self.last = time.monotonic(); self.until = 0; self.clip = None; self.down = False; self.bits = games.Bits(); self.hover = -1; self.paused = False; self.talk = None; self.muted = False
        self.timer = QTimer(self); self.timer.setTimerType(Qt.PreciseTimer); self.timer.timeout.connect(self.frame); self.timer.start(16)
        self.mic, self.spk = kiosk.mic, kiosk.spk; self.mic.voice.connect(self.heard)

    # ---- things the games call
    def say(self, key, slow, then):
        if not key: QTimer.singleShot(50, then); return
        self.mic.listen(False); f = voice_file(key, slow); g = self.game
        if f:      # the talking face says everything the game says, sound on or muted
            text_ = g.label if g and key == g.item else key.replace('_', ' ')
            self.talk = dict(key=key, shapes=mouth.shapes_for(key, text_, core.ASSETS), snd=mouth.sound_of(f), t0=time.monotonic())
        def done():
            self.talk = None; then()
        self.spk.play(f if not self.muted else None, done)
    def say_back(self, clip, key, then):
        """Say the word; first play the player's own voice back if that is switched on."""
        if clip and self.s['echo'] and not self.muted:
            f = core.temp_clip()
            if core.save_wav(f, clip, False): self.mic.listen(False); self.spk.play(f, lambda: self.say(key, False, then)); return
        self.say(key, False, then)
    def set_mute(self, on):
        self.muted = on
        if on and self.spk.busy: then = self.spk.then; self.spk.stop(); self.spk.play(None, then)      # go quiet now, keep the game moving
    def open_ears(self):
        """Listen as soon as the speakers have gone quiet: 0.1 s of calm, or 0.28 s at most."""
        self.mic.calm = 0; self.opening = time.monotonic(); QTimer.singleShot(20, self._ears)
    def _ears(self):
        if self.mic.calm < 5 and time.monotonic() - self.opening < .28: QTimer.singleShot(20, self._ears); return
        if self.game and self.game.phase == 'listen' and not self.paused and not self.spk.busy and self.s['ears'] == 'voice': self.mic.listen(True)
    def close_ears(self): self.mic.listen(False)
    def hearing(self): return bool(self.mic.clip)
    def level(self): return self.mic.level if self.mic.listening else 0.0
    def log(self, *a): core.log_turn(*a)
    def game_over(self): self.mode = 'won'; self.clock = 0; self.bits.party(); self.say('you_did_it', False, lambda: None)
    def heard(self, clip):
        if self.mode == 'game' and self.game and not self.paused: self.game.voice(clip)

    def start(self, cls):
        items = self.s.active(cls.key)
        if not items: return
        self.mode = 'game'; self.mic.start(); self.game = cls(self, items, self.s['rounds'])
    def home(self):
        self.talk = None; self.mic.listen(False); self.spk.stop(); self.game = None; self.clock = 0; self.mode = 'alldone' if self.time_up() else 'menu'
    def begin_timer(self): self.until = time.monotonic() + self.s['minutes'] * 60 if self.s['minutes'] else 0
    def time_up(self): return bool(self.until) and time.monotonic() >= self.until
    def pause(self, on):
        if on and not self.paused:
            self.mic.listen(False); self.spk.stop(); self.held_at = time.monotonic()
        elif not on and self.paused:
            if self.until: self.until += time.monotonic() - self.held_at
            g = self.game
            if g and self.mode == 'game':
                if g.phase in ('model', 'listen'): g.model()
                elif g.phase in ('act', 'cheer'): g.audio = True
        self.paused = on; self.last = time.monotonic()

    def frame(self):
        now = time.monotonic(); dt = min(.05, now - self.last); self.last = now
        if self.paused: return
        self.clock += dt; self.bits.tick(dt)
        if self.mode == 'game':
            g = self.game; was = g.phase; n = g.n; g.tick(dt)
            if self.mode == 'game' and self.time_up() and g.n != n: self.home()       # finish the turn, then stop
        elif self.mode == 'won':
            if random.random() < dt * 2: self.bits.party(random.uniform(250, 1350), 300, 30)
            if self.clock > 4.5: self.home()
        elif self.mode == 'menu' and self.time_up(): self.mode = 'alldone'; self.clock = 0
        self.update()

    # ---- drawing
    def view(self):
        s = min(self.width() / W, self.height() / H); return s, (self.width() - W * s) / 2, (self.height() - H * s) / 2
    def at(self, pos): s, x, y = self.view(); return (pos.x() - x) / s, (pos.y() - y) / s
    def setup(self, p): s, x, y = self.view(); p.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform | QPainter.TextAntialiasing); p.translate(x, y); p.scale(s, s)

    def paintEvent(self, _):
        key = (self.mode if self.mode != 'game' else self.game.key, self.width(), self.height())
        if key != self.bgkey:
            self.bg = QPixmap(self.size() * self.devicePixelRatioF()); self.bg.setDevicePixelRatio(self.devicePixelRatioF()); self.bg.fill(QColor('#BFE6FF')); q = QPainter(self.bg); self.setup(q)
            if self.mode == 'game': self.game.back(q)
            elif self.mode == 'alldone': games.sky(q, '#26305E', '#4A5590', '#37406F', 700)
            else: games.sky(q, '#A9DCFF', '#EAF7FF'); games.cloud(q, 120, 150); games.cloud(q, 1480, 130, 1.1)
            q.end(); self.bgkey = key
        p = QPainter(self); p.drawPixmap(0, 0, self.bg); self.setup(p)
        getattr(self, 'draw_' + self.mode)(p); self.bits.draw(p); self.draw_lock(p); p.end()

    def draw_lock(self, p):
        c = QColor('#fff') if self.mode == 'alldone' or (self.mode == 'game' and self.game.key == 'numbers') else INK; p.setOpacity(.55); box(p, 1548, 24, 30, 24, 6, c, c, 0); p.setPen(QPen(c, 5)); p.setBrush(Qt.NoBrush); p.drawArc(QRectF(1553, 10, 20, 28), 0, 180 * 16); p.setOpacity(1)
        if self.muted:
            p.setPen(Qt.NoPen); p.setBrush(c); q = QPainterPath(); q.moveTo(1490, 26); q.lineTo(1499, 26); q.lineTo(1511, 15); q.lineTo(1511, 49); q.lineTo(1499, 38); q.lineTo(1490, 38); q.closeSubpath(); p.drawPath(q); p.setPen(QPen(QColor('#E23B35'), 6, Qt.SolidLine, Qt.RoundCap)); p.drawLine(QPointF(1486, 12), QPointF(1522, 50))
        if self.until and self.mode in ('menu', 'game'):
            left = (self.until - time.monotonic()) / 60
            if left <= 5:                               # the same 5-4-3-2-1 as a printed countdown board
                for i in range(5):
                    on = left > 4 - i; c = ['#8ED6B0', '#BFE3A0', '#FFE48A', '#FAC27A', '#F5A097'][i]; p.setOpacity(1 if on else .25); dot(p, 1566, 120 + i * 62, 25, c if on else '#fff', INK, 4); text(p, str(5 - i), 1566, 119 + i * 62, 32)
                p.setOpacity(1)

    def draw_game(self, p):
        g = self.game; g.draw(p)
        at = g.mouth_spot()
        if at:
            tk = self.talk
            draw_mouth(p, *at, mouth.pose(tk['shapes'], tk['snd'], time.monotonic() - tk['t0']) if tk else mouth.SHAPES['rest'], bool(tk), g.mouth_size, self.clock)
        g.bits.draw(p)
        box(p, 24, 20, 78, 70, 20, '#fff', INK, 5); h = QPainterPath(); h.moveTo(40, 54); h.lineTo(63, 32); h.lineTo(86, 54); p.setPen(QPen(INK, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(Qt.NoBrush); p.drawPath(h); p.drawRect(QRectF(48, 54, 30, 22))
        for i in range(g.total): dot(p, 126 + i * 26, 55, 8, '#FFD23F' if i < g.n else '#fff', INK, 3)
        if g.phase in ('model', 'listen', 'act'):       # the microphone shows only once it is really listening, so a quick answer is not lost
            soon = g.phase == 'listen' and self.s['ears'] == 'voice' and not self.mic.listening
            self.ears(p, *g.ear, 'model' if soon else g.phase)

    def ears(self, p, x, y, phase):
        """Speaker = listen to me. Microphone with moving rings = your turn."""
        if phase == 'listen':
            l = self.level(); b = 1 + .05 * math_sin(self.clock * 3)
            for i, c in enumerate(('#D8F5E2', '#A9E6BF')): dot(p, x, y, (54 + 12 * (2 - i)) * b + l * (90 - 34 * i), c)
            dot(p, x, y, 52, '#2FA85A', '#fff', 5); box(p, x - 12, y - 30, 24, 40, 12, '#fff', '#fff', 0); p.setPen(QPen(QColor('#fff'), 5, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush); p.drawArc(QRectF(x - 21, y - 20, 42, 42), 180 * 16, 180 * 16); p.drawLine(QPointF(x, y + 22), QPointF(x, y + 32))
        elif phase == 'model':
            dot(p, x, y, 52, '#F5A623', '#fff', 5); s = QPainterPath(); s.moveTo(x - 28, y - 10); s.lineTo(x - 14, y - 10); s.lineTo(x + 2, y - 25); s.lineTo(x + 2, y + 25); s.lineTo(x - 14, y + 10); s.lineTo(x - 28, y + 10); s.closeSubpath(); p.setPen(Qt.NoPen); p.setBrush(QColor('#fff')); p.drawPath(s)
            p.setPen(QPen(QColor('#fff'), 5, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush); [p.drawArc(QRectF(x - r, y - r, 2 * r, 2 * r), -40 * 16, 80 * 16) for r in (15, 15 + 11 * (int(self.clock * 5) % 2 + 1))]

    TILES = [(games.ALL[i], 55 + (i if i < 4 else i - 4) * 378 + (189 if i > 3 else 0), 150 + (i > 3) * 350) for i in range(7)]
    def draw_menu(self, p):
        text(p, 'What do you want to play?', 800, 80, 60)
        for i, (g, x, y) in enumerate(self.TILES):
            on = bool(self.s.active(g.key)); up = 8 if i == self.hover and on else 0; p.setOpacity(1 if on else .4)
            box(p, x, y - up, 356, 320, 36, '#fff', games.FOAM[i % 6], 9); self.icon(p, g.key, x + 178, y + 128 - up); text(p, g.title, x + 178, y + 250 - up, 42, w=300); text(p, NOTE[g.key], x + 178, y + 293 - up, 22, '#5B6874', bold=False)
        p.setOpacity(1)
    def icon(self, p, k, x, y):
        t = self.clock
        if k == 'letters': [foam(p, c, x + d, y + e + math_sin(t * 2 + d) * 5, 115, games.FOAM[j], r) for j, (c, d, e, r) in enumerate((('A', -92, 8, -10), ('B', 0, -8, 4), ('C', 92, 8, 10)))]
        elif k == 'numbers': [foam(p, c, x + d, y + math_sin(t * 2 + d) * 5, 125, games.FOAM[j + 2]) for j, (c, d) in enumerate((('1', -88), ('2', 0), ('3', 88)))]
        elif k == 'colors': [dot(p, x + a, y + b, r + math_sin(t * 2 + a) * 3, c, INK, 5) for a, b, r, c in ((-78, 12, 48, '#E23B35'), (76, 14, 48, '#2F7DE1'), (0, -38, 48, '#FFD23F'), (0, 48, 42, '#2FA85A'))]
        elif k == 'vc':
            dot(p, x, y - 24 + math_sin(t * 2) * 6, 72, '#8A4FD0', INK, 6); yy = y - 24 + math_sin(t * 2) * 6; p.drawLine(QPointF(x - 34, yy + 64), QPointF(x - 20, yy + 94)); p.drawLine(QPointF(x + 34, yy + 64), QPointF(x + 20, yy + 94)); box(p, x - 24, yy + 92, 48, 32, 7, '#C98B4E', INK, 5); text(p, 'up', x, yy - 4, 58, '#fff')
        elif k == 'cv': pic(p, 'go', x, y, 170, math_sin(t * 2) * 5)
        elif k == 'cvc': gear(p, x - 62, y + 12, 68, t * .6, '#FFD23F'); gear(p, x + 58, y - 28, 56, -t * .73, '#FF8A2B'); gear(p, x + 66, y + 54, 32, t * 1.1, '#8AD19B', 8)
        else: pic(p, 'choo-choo', x + math_sin(t * 2) * 8, y, 180)
    def face(self, p, x, y, size=250):
        tk = self.talk if self.s['mouth'] else None
        if not self.s['mouth']: return
        draw_mouth(p, x, y, mouth.pose(tk['shapes'], tk['snd'], time.monotonic() - tk['t0']) if tk else mouth.SHAPES['rest'], bool(tk), size, self.clock)
    def draw_won(self, p):
        self.face(p, 1290, 650, 230)
        self._won(p)
    def _won(self, p): [games.Balloon.star(p, 400 + i * 200, 420 - 70 * (1 - abs(i - 2) / 2) + math_sin(self.clock * 3 + i) * 12, 95 * games.ease(self.clock * 2 - i * .25) + .1, True) for i in range(5)]; text(p, 'You did it!', 800, 660, 110)
    def draw_alldone(self, p): dot(p, 800, 330, 150, '#F4E7B0'); dot(p, 745, 300, 24, '#DFCF8E'); dot(p, 850, 380, 34, '#DFCF8E'); text(p, 'All done for now', 800, 590, 100, '#fff'); text(p, 'That was great talking.', 800, 690, 46, '#DDE3F5', bold=False)

    # ---- mouse and keys
    def mousePressEvent(self, e):
        x, y = self.at(e.pos())
        if x > 1500 and y < 80: self.k.ask_pin(); return
        if e.button() != Qt.LeftButton: return
        if self.mode == 'menu':
            for g, tx, ty in self.TILES:
                if tx < x < tx + 356 and ty < y < ty + 320: self.start(g); return
        elif self.mode == 'game':
            if x < 115 and y < 105: self.home(); return
            self.down = True; self.game.tap(x, y)
    def mouseMoveEvent(self, e):
        x, y = self.at(e.pos()); self.hover = next((i for i, (_, a, b) in enumerate(self.TILES) if a < x < a + 356 and b < y < b + 320), -1)
        if self.down and self.game: self.game.drag(x, y)
    def mouseReleaseEvent(self, e):
        if self.down and self.game: self.game.drop(*self.at(e.pos()))
        self.down = False
    def key(self, e):
        if e.key() == Qt.Key_Escape: self.k.ask_pin()
        elif e.key() in (Qt.Key_F8, Qt.Key_VolumeMute): self.set_mute(not self.muted)
        elif self.mode == 'game':
            if e.key() in (Qt.Key_F9, Qt.Key_PageDown): self.game.voice()       # grown-up heard the player, microphone did not
            elif re.fullmatch('[A-Za-z]', e.text() or ''): self.game.typed(e.text())


from math import log as math_log, sin as math_sin

STYLE = """
QWidget#panel,QWidget#pin{background:#F6F8FA;border:4px solid #25303B;border-radius:22px}
QLabel,QCheckBox,QPushButton,QLineEdit,QComboBox,QTableWidget,QTabBar::tab{color:#1E2730;font-size:17px}
QPushButton{background:#fff;border:2px solid #B7C2CC;border-radius:9px;padding:8px 14px} QPushButton:hover{border-color:#2F7DE1} QPushButton:focus{border-color:#2F7DE1}
QPushButton:disabled{color:#78838D;background:#EBEFF2} QPushButton:checked{background:#2F6FC4;color:#fff;border-color:#2F6FC4}
QPushButton#go{background:#1F7F43;color:#fff;border-color:#1F7F43;font-weight:bold} QPushButton#stop{background:#B52F2A;color:#fff;border-color:#B52F2A;font-weight:bold}
QTabWidget::pane{border:0;border-top:2px solid #CBD4DC} QTabWidget>QWidget>QWidget{background:#F6F8FA} QTabBar::tab{padding:11px 20px;background:transparent} QTabBar::tab:selected{font-weight:bold;border-bottom:4px solid #2F6FC4}
QTableWidget{background:#fff;border:1px solid #CBD4DC;gridline-color:#E4E9ED} QHeaderView::section{background:#EBEFF2;color:#1E2730;font-size:15px;padding:6px;border:0} QLineEdit,QComboBox{background:#fff;border:2px solid #B7C2CC;border-radius:8px;padding:7px} QComboBox QAbstractItemView{background:#fff;color:#1E2730}
QProgressBar{border:2px solid #B7C2CC;border-radius:9px;background:#fff;height:24px} QProgressBar::chunk{background:#2FA85A;border-radius:6px} QSlider{min-height:30px}
QDialog,QMessageBox,QFileDialog{background:#F6F8FA} QWidget#news{background:#FFF1C2;border:2px solid #E0C46A;border-radius:10px}
"""


class Pin(QWidget):
    """Number pad. Three wrong tries or 20 quiet seconds closes it."""
    def __init__(self, kiosk, title, done, cancel=True):
        super().__init__(kiosk); self.setObjectName('pin'); self.setAttribute(Qt.WA_StyledBackground); self.done, self.k, self.bad = done, kiosk, 0
        v = QVBoxLayout(self); v.setContentsMargins(34, 26, 34, 26); v.setSpacing(12); self.title = QLabel(title, alignment=Qt.AlignCenter, wordWrap=True); self.title.setStyleSheet('font-size:23px;font-weight:bold'); v.addWidget(self.title)
        self.show_ = QLabel('', alignment=Qt.AlignCenter); self.show_.setStyleSheet('font-size:38px'); self.show_.setMinimumHeight(56); v.addWidget(self.show_); g = QGridLayout(); g.setSpacing(9); v.addLayout(g); self.val = ''
        for i, t in enumerate(['1', '2', '3', '4', '5', '6', '7', '8', '9', 'Cancel' if cancel else '', '0', 'Delete']):
            if not t: continue
            b = QPushButton(t); b.setFixedSize(104, 66); b.setFocusPolicy(Qt.NoFocus); b.clicked.connect(lambda _, t=t: self.hit(t)); g.addWidget(b, i // 3, i % 3)
            if t.isdigit(): b.setStyleSheet('font-size:27px;font-weight:bold')
        self.idle = QTimer(self, singleShot=True); self.idle.timeout.connect(lambda: done(None))
        if cancel: self.idle.start(20000)
        self.can = cancel; self.adjustSize(); self.move((kiosk.width() - self.width()) // 2, (kiosk.height() - self.height()) // 2); self.show(); self.raise_()
    def hit(self, t):
        if self.can: self.idle.start(20000)
        if t == 'Cancel': self.done(None); return
        self.val = self.val[:-1] if t == 'Delete' else self.val + t; self.show_.setText('●  ' * len(self.val))
        if len(self.val) == 4: v, self.val = self.val, ''; QTimer.singleShot(130, lambda: self.done(v))
    def wrong(self):
        self.bad += 1; self.show_.setText(''); self.title.setText('That PIN did not match. Try again.')
        return self.bad >= 3
    def key(self, e):
        if e.text().isdigit() and e.text().isascii(): self.hit(e.text())
        elif e.key() == Qt.Key_Backspace: self.hit('Delete')
        elif e.key() == Qt.Key_Escape and self.can: self.hit('Cancel')


class Meter(QWidget):
    """Loudness now, and the line a sound has to cross to count."""
    def __init__(self, mic): super().__init__(); self.mic = mic; self.setFixedSize(430, 46)
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing); at = lambda v: 4 + 422 * min(1, max(0, math_log(max(v, 1) / 15) / math_log(800)))
        line = at(self.mic.threshold()); x = at(self.mic.rms) if self.mic.ok else 4; box(p, 2, 8, 426, 28, 9, '#fff', '#B7C2CC', 2)
        p.setPen(Qt.NoPen); p.setBrush(QColor('#2FA85A' if x >= line else '#A9B4BE')); p.drawRoundedRect(QRectF(4, 11, max(0, x - 4), 22), 6, 6); p.setPen(QPen(INK, 4)); p.drawLine(QPointF(line, 2), QPointF(line, 43)); p.end()


class Panel(QWidget):
    """The grown-ups' area."""
    def __init__(self, k):
        super().__init__(k); self.k, self.s = k, k.s; self.setObjectName('panel'); self.setAttribute(Qt.WA_StyledBackground); self.rec = None
        w, h = min(1120, k.width() - 30), min(780, k.height() - 30); self.setGeometry((k.width() - w) // 2, (k.height() - h) // 2, w, h)
        v = QVBoxLayout(self); v.setContentsMargins(24, 18, 24, 18); top = QHBoxLayout(); v.addLayout(top); t = QLabel('Grown-ups'); t.setStyleSheet('font-size:27px;font-weight:bold'); top.addWidget(t); top.addStretch()
        b = QPushButton('Start the game' if not k.locked else 'Back to the game'); b.setObjectName('go'); b.clicked.connect(k.close_panel); top.addWidget(b)
        x = QPushButton('Close ' + NAME); x.setObjectName('stop'); x.clicked.connect(k.leave); top.addWidget(x)
        self.news = QWidget(); self.news.setObjectName('news'); h = QHBoxLayout(self.news); h.setContentsMargins(14, 8, 8, 8); self.newst = QLabel(''); h.addWidget(self.newst, 1); b = QPushButton('Skip this version'); b.clicked.connect(self.skip_news); h.addWidget(b)
        b = QPushButton('Close and update' if update_now.can_install() else 'Close and download'); b.setObjectName('go'); b.clicked.connect(k.download); h.addWidget(b); self.news.hide(); v.addWidget(self.news)
        self.tabs = QTabWidget(); self.tabs.setMinimumSize(200, 150); v.addWidget(self.tabs, 1)
        for n, f in (('Words', self.words), ('Sound', self.sound), ('Play', self.play), ('Screens', self.screens), ('Progress', self.progress)): self.tabs.addTab(self.scroll(f()), n)
        self.tabs.currentChanged.connect(lambda i: self.fill_progress() if i == 4 else None); self.meter = QTimer(self); self.meter.timeout.connect(self.tickm); self.meter.start(50); k.mic.start(); self.show(); self.raise_()
        k.updates.checked.connect(self.checked); k.updates.look()          # only here: nothing goes online while a child is playing

    @staticmethod
    def scroll(w):
        from PyQt5.QtWidgets import QScrollArea, QFrame
        a = QScrollArea(); a.setWidget(w); a.setWidgetResizable(True); a.setFrameShape(QFrame.NoFrame); a.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff); a.setMinimumSize(200, 120); a.setStyleSheet('QScrollArea,QScrollArea>QWidget>QWidget{background:#F6F8FA}'); return a
    def page(self): w = QWidget(); l = QVBoxLayout(w); l.setContentsMargins(6, 16, 6, 4); l.setSpacing(12); return w, l
    def note(self, s): q = QLabel(s, wordWrap=True); q.setStyleSheet('color:#46525D;font-size:16px'); return q
    def row(self, l, name, *ws):
        h = QHBoxLayout(); q = QLabel(name); q.setMinimumWidth(270); h.addWidget(q); [h.addWidget(x) for x in ws]; h.addStretch(); l.addLayout(h)
    def pick(self, l, name, key, opts, after=None):
        bs = []
        for t, val in opts:
            b = QPushButton(t, checkable=True, checked=self.s[key] == val); bs.append(b)
            def hit(_, b=b, val=val): self.s[key] = val; [o.setChecked(o is b) for o in bs]; after and after()
            b.clicked.connect(hit)
        self.row(l, name, *bs)

    # words
    def words(self):
        w, l = self.page(); l.addWidget(self.note('Tick the words you want in the game. A few words said many times works better than a long list. Record your own voice, or use a sound file, for anything the game says; it replaces the computer voice.'))
        h = QHBoxLayout(); l.addLayout(h); self.gb = {}
        for g in games.ALL: b = QPushButton(NOTE[g.key].capitalize() if g.key in ('letters', 'numbers', 'colors') else g.key.upper(), checkable=True); b.setToolTip(g.title); b.clicked.connect(lambda _, k=g.key: self.fill(k)); h.addWidget(b); self.gb[g.key] = b
        h.addStretch(); self.add = QPushButton('Add a word…'); self.add.clicked.connect(self.new_word); h.addWidget(self.add)
        h2 = QHBoxLayout(); l.addLayout(h2); b = QPushButton('Game phrases', checkable=True); b.setToolTip('Yes! I heard you! You did it! Wow!'); b.clicked.connect(lambda _: self.fill('phrases')); h2.addWidget(b); self.gb['phrases'] = b; h2.addSpacing(24); f = QPushButton('Use a folder of sounds…'); f.clicked.connect(self.folder); h2.addWidget(f); e = QPushButton('Save list of everything it says…'); e.clicked.connect(self.save_list); h2.addWidget(e); h2.addStretch()
        self.tb = QTableWidget(0, 5); self.tb.setHorizontalHeaderLabels(['In the game', '', 'Voice', 'Your voice', 'Picture']); self.tb.verticalHeader().hide(); self.tb.setSelectionMode(QTableWidget.NoSelection); self.tb.setFocusPolicy(Qt.NoFocus); self.tb.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents); self.tb.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch); self.tb.setIconSize(QSize(46, 46)); l.addWidget(self.tb)
        self.msg = QLabel(''); self.msg.setStyleSheet('font-weight:bold;color:#1F5FA8'); l.addWidget(self.msg); self.fill('cv'); return w
    def fill(self, g):
        self.stop_rec(); self.cur = g; [b.setChecked(k == g) for k, b in self.gb.items()]; self.add.setVisible(g in ('cv', 'vc', 'cvc', 'cvcv')); it = PHRASES if g == 'phrases' else self.s.items(g); self.tb.setRowCount(0); self.tb.setRowCount(len(it))
        for r, (k, t) in enumerate(it):
            self.tb.setRowHeight(r, 60); c = QCheckBox('  ' + t); c.setStyleSheet('font-size:21px;margin-left:12px'); has = bool(voice_file(k)); c.setChecked(g == 'phrases' or (k in self.s['on'][g] and has)); c.setEnabled(has and g != 'phrases'); g != 'phrases' and c.toggled.connect(lambda on, k=k, g=g: self.turn(g, k, on)); self.tb.setCellWidget(r, 0, c)
            f = core.pic_file(k) if g not in ('letters', 'numbers', 'colors', 'phrases') else None; i = QTableWidgetItem(); i.setIcon(QIcon(f) if f else QIcon()); i.setFlags(Qt.ItemIsEnabled); self.tb.setItem(r, 1, i)
            p = QPushButton('Hear it'); p.setEnabled(has); p.clicked.connect(lambda _, k=k: self.k.spk.play(voice_file(k))); self.tb.setCellWidget(r, 2, self.pad(p))
            own = os.path.exists(core.own_voice(k)); m = QPushButton('Record again' if own else 'Record'); m.clicked.connect(lambda _, k=k, m=m: self.record(k, m)); fl = QPushButton('File…'); fl.clicked.connect(lambda _, k=k: self.one_file(k)); ws = [m, fl]
            extra = k in self.s['extra']
            if own and not extra: u = QPushButton('Use computer voice'); u.clicked.connect(lambda _, k=k: (os.remove(core.own_voice(k)), self.fill(self.cur))); ws.append(u)
            self.tb.setCellWidget(r, 3, self.pad(*ws)); ws = []
            if g not in ('letters', 'numbers', 'colors', 'phrases'):
                q = QPushButton('Photo…'); q.clicked.connect(lambda _, k=k: self.photo(k)); ws.append(q)
                if os.path.exists(os.path.join(core.DATA, 'pics', k + '.png')): u = QPushButton('Remove photo'); u.clicked.connect(lambda _, k=k: (os.remove(os.path.join(core.DATA, 'pics', k + '.png')), games.forget_pics(), self.fill(self.cur))); ws.append(u)
                if extra: d = QPushButton('Delete word'); d.clicked.connect(lambda _, k=k, t=t: self.delete(k, t)); ws.append(d)
            self.tb.setCellWidget(r, 4, self.pad(*ws))
    @staticmethod
    def pad(*ws): w = QWidget(); h = QHBoxLayout(w); h.setContentsMargins(6, 5, 6, 5); [h.addWidget(x) for x in ws]; return w
    def one_file(self, k):
        f, _ = QFileDialog.getOpenFileName(self, 'Choose a sound file', QDir.homePath(), 'WAV sound (*.wav *.WAV)', options=QFileDialog.DontUseNativeDialog)
        if not f: return
        why = core.import_wav(f, k)
        if why: self.msg.setText('Could not use that file: ' + why + '.'); return
        self.msg.setText('Done. Here is how it sounds.'); self.k.spk.play(core.own_voice(k)); QTimer.singleShot(0, lambda: self.fill(self.cur))
    def folder(self):
        d = QFileDialog.getExistingDirectory(self, 'Choose the folder with your sound files', QDir.homePath(), QFileDialog.ShowDirsOnly | QFileDialog.DontUseNativeDialog)
        if not d: return
        names = core.match_names(self.s); used, bad, other = 0, [], []
        for fn in sorted(os.listdir(d)):
            stem, ext = os.path.splitext(fn)
            if ext.lower() != '.wav': continue
            keys = names.get(core._norm(stem))
            if not keys: other.append(fn); continue
            for k in keys:
                why = core.import_wav(os.path.join(d, fn), k)
                if why: bad.append('%s (%s)' % (fn, why)); break
                used += 1
        m = 'Used %d sound%s.' % (used, '' if used == 1 else 's')
        if bad: m += ' Could not use: ' + ', '.join(bad[:4]) + ('…' if len(bad) > 4 else '') + '.'
        if other: m += ' Names not matched: ' + ', '.join(other[:5]) + ('…' if len(other) > 5 else '') + '.'
        self.msg.setWordWrap(True); self.msg.setText(m); self.fill(self.cur)
    def save_list(self):
        f, _ = QFileDialog.getSaveFileName(self, 'Save the list', os.path.join(QDir.homePath(), 'say-it-play-it-voice-list.csv'), 'Spreadsheet (*.csv)', options=QFileDialog.DontUseNativeDialog)
        if not f: return
        import csv
        group = dict({g.key: g.title for g in games.ALL}, phrases='Game phrases')
        try:
            with open(f, 'w', newline='', encoding='utf-8-sig') as o:
                c = csv.writer(o); c.writerow(['Game', 'The voice says', 'File name', 'Your recording'])
                for g, k, said, fn in core.everything(self.s): c.writerow([group[g], said, fn, 'yes' if os.path.exists(core.own_voice(k)) else ''])
            self.msg.setText('List saved to ' + f)
        except OSError as e: self.msg.setText('Could not save: %s' % e.strerror)
    def turn(self, g, k, on): s = self.s['on'][g]; on and k not in s and s.append(k); (not on) and k in s and s.remove(k); self.s.save()
    def record(self, k, b):
        if self.rec: self.stop_rec(); return
        if not self.k.mic.ok: self.msg.setText('No microphone found. Check the Sound tab.'); return
        self.k.spk.stop(); self.rec = (k, b); self.k.mic.record = []; b.setText('Stop'); self.msg.setText('Recording. Say the word once, then press Stop.'); tok = self.rec; QTimer.singleShot(4000, lambda: self.rec is tok and self.stop_rec())
    def stop_rec(self):
        if not self.rec: return
        (k, b), self.rec = self.rec, None; raw, self.k.mic.record = b''.join(self.k.mic.record or []), None
        if core.save_wav(core.own_voice(k), raw):
            if k in self.s['extra'] and k not in self.s['on'][self.cur]: self.turn(self.cur, k, True)
            self.msg.setText('Saved. Here is how it sounds.'); self.k.spk.play(core.own_voice(k)); QTimer.singleShot(0, lambda: self.fill(self.cur))
        else: b.setText('Record'); self.msg.setText('That was too quiet to use. Move closer and try again.')
    def photo(self, k):
        f, _ = QFileDialog.getOpenFileName(self, 'Choose a picture', QDir.homePath(), 'Pictures (*.png *.jpg *.jpeg *.bmp *.webp *.gif)', options=QFileDialog.DontUseNativeDialog)
        if not f: return
        from PyQt5.QtGui import QImageReader
        rd = QImageReader(f); rd.setAutoTransform(True); im = rd.read()
        if im.isNull(): self.msg.setText('That picture could not be opened.'); return
        n = min(im.width(), im.height()); im = im.copy((im.width() - n) // 2, (im.height() - n) // 2, n, n).scaled(420, 420, Qt.KeepAspectRatio, Qt.SmoothTransformation); out = QImage(im.size(), QImage.Format_ARGB32); out.fill(0); p = QPainter(out); p.setRenderHint(QPainter.Antialiasing); c = QPainterPath(); c.addRoundedRect(QRectF(out.rect()), 60, 60); p.setClipPath(c); p.drawImage(0, 0, im); p.end(); out.save(os.path.join(core.DATA, 'pics', k + '.png')); games.forget_pics(); self.fill(self.cur); self.msg.setText('Picture saved.')
    def new_word(self):
        g = self.cur; t, ok = QInputDialog.getText(self, 'Add a word', 'Word to add' + (' (put a dash between the two beats, like yo-yo):' if g == 'cvcv' else ':')); t = ' '.join(t.split())[:14]
        if g == 'cvc': t = re.sub('[^A-Za-z]', '', t)[:8]        # this game is built from letter tiles
        if not ok or not t: return
        k = re.sub('[^a-z0-9-]', '', t.lower())
        if not k or any(k == x for q in GAMES for x, _ in self.s.items(q)): self.msg.setText('That word is already here.'); return
        self.s['extra'][k] = dict(text=t, game=g); self.s.save(); self.fill(g); self.tb.scrollToBottom(); self.msg.setText('Added. Now press Record beside it and say the word.')
    def delete(self, k, t):
        if QMessageBox.question(self, 'Delete word', 'Delete “%s” and its recording?' % t) != QMessageBox.Yes: return
        self.s['extra'].pop(k); self.turn(self.cur, k, False)
        for f in (core.own_voice(k), os.path.join(core.DATA, 'pics', k + '.png')): os.path.exists(f) and os.remove(f)
        self.fill(self.cur)

    # sound
    def slider(self, key, a, b): s = QSlider(Qt.Horizontal, minimum=a, maximum=b, value=self.s[key]); s.setFixedWidth(330); s.valueChanged.connect(lambda v: self.s.__setitem__(key, v)); return s
    def sound(self):
        w, l = self.page(); self.bar = Meter(self.k.mic); self.got = QLabel(''); self.got.setMinimumWidth(220); self.row(l, 'Microphone test', self.bar, self.got); self.gotat = 0
        l.addWidget(self.note('A sound has to pass the dark line to count. Room noise should stay left of it; voices should go past it.'))
        self.chk = QPushButton('Check my room'); self.chk.setObjectName('go'); self.chk.clicked.connect(self.room1); self.clr = QPushButton('Forget room check'); self.clr.clicked.connect(self.room0); self.clr.setVisible(bool(self.s['gate'])); self.row(l, 'Background noise', self.chk, self.clr)
        self.rm = self.note('Does it react to background sounds? Run this with the TV, fans and people as they usually are.' if not self.s['gate'] else 'Set for your room. Run it again if you move the microphone or the room gets louder.'); self.rm.setMinimumHeight(48); l.addWidget(self.rm)
        c = QComboBox(); c.addItem('Computer’s default microphone', ''); [c.addItem(x, x) for x in Mic.sources()]; i = c.findData(self.s['source']); i = i if i >= 0 or not core.WINDOWS else next((j for j in range(1, c.count()) if self.s['source'].startswith(c.itemData(j))), 0); c.setCurrentIndex(max(0, i)); c.setMaximumWidth(560)
        def ch(i): self.s['source'] = c.itemData(i); self.k.mic.stop(); self.k.mic.start()
        c.activated.connect(ch); self.row(l, 'Microphone', c); self.row(l, 'How easily it hears voices', QLabel('Loud only'), self.sens(), QLabel('Very quiet')); t = QPushButton('Play a word'); t.clicked.connect(lambda: self.k.spk.play(voice_file('go'))); self.row(l, 'Volume', self.slider('volume', 10, 100), t)
        mu = QPushButton('Muted' if self.k.stage.muted else 'Mute', checkable=True, checked=self.k.stage.muted); mu.toggled.connect(lambda on: (self.k.stage.set_mute(on), mu.setText('Muted' if on else 'Mute'))); self.row(l, 'Game sound', mu, QLabel('Or press F8 while playing. The microphone stays on.'))
        self.pick(l, 'Who decides a try counts', 'ears', (('The microphone', 'voice'), ('Me, with F9', 'helper'))); self.pick(l, 'Count whispers and “sss”', 'whisper', (('No', False), ('Yes', True)))
        self.pick(l, 'Play the player’s voice back', 'echo', (('Off', False), ('On', True))); l.addWidget(self.note('With this on, the player hears their own try, then the clear word. The sound is kept only until the next try and is never saved.')); l.addStretch(); self.k.mic.voice.connect(self.heard); return w
    def sens(self): self.sl = self.slider('sensitivity', 1, 10); return self.sl
    def room0(self): self.s['gate'] = 0; self.clr.hide(); self.rm.setText('Room check cleared.')
    def room1(self):
        """Listen to the room, then to a voice, and set the line between them."""
        if not self.k.mic.ok: self.rm.setText('No microphone found. Plug one in or choose another, then try again.'); return
        self.chk.setEnabled(False); self.k.spk.stop(); self.k.mic.measure = []; self.count(8, 'Step 1 of 2: stay quiet and let the room sound the way it usually does…  %d', self.room2)
    def room2(self): self.quiet, self.k.mic.measure = self.k.mic.measure, []; self.count(8, 'Step 2 of 2: from the player’s seat, say “no” several times, at the player’s usual loudness…  %d', self.room3)
    def room3(self):
        v, self.k.mic.measure = self.k.mic.measure, None; g = Mic.find_gate(self.quiet, v); self.chk.setEnabled(True)
        if g: self.s['gate'] = round(g); self.sl.setValue(5); self.clr.show(); self.rm.setText('Done. Your room is set. Try a word and watch the bar pass the line.')
        else: self.rm.setText('The room was about as loud as the voice, so nothing was changed. Move the microphone closer to the player, turn the TV down, or choose “Me, with F9” below.')
    def count(self, n, msg, then):
        if self.k.panel is not self: self.k.mic.measure = None; return
        if n == 0: then(); return
        self.rm.setText(msg % n); QTimer.singleShot(1000, lambda: self.count(n - 1, msg, then))
    def heard(self, _): self.gotat = time.monotonic()
    def tickm(self):
        m = self.k.mic
        if self.tabs.currentIndex() == 1:
            if not m.listening and not self.k.spk.busy and time.monotonic() - self.k.spk.ended > .3: m.listen(True)
            self.bar.update(); self.got.setText('No microphone found' if not m.ok else 'Heard a voice' if time.monotonic() - self.gotat < 1.3 else m.why[0] if time.monotonic() - m.why[1] < 1.3 else 'Listening…')
        elif m.listening: m.listen(False)

    # play
    def play(self):
        w, l = self.page(); self.pick(l, 'Words in one game', 'rounds', [(str(n), n) for n in (3, 5, 8, 10)]); self.pick(l, 'Wait for a try', 'wait', [('%d seconds' % n, n) for n in (5, 8, 12, 20)]); l.addWidget(self.note('If the player stays quiet, the word is said again slowly. If they are still quiet, the game goes ahead by itself, so silence never means losing.'))
        self.pick(l, 'Play time', 'minutes', [('No limit', 0)] + [('%d min' % n, n) for n in (10, 15, 20, 30)], self.k.stage.begin_timer); l.addWidget(self.note('In the last five minutes, 5-4-3-2-1 counts down on the side, like a printed countdown board. The current turn finishes first, then “All done” stays up until you type the PIN.'))
        self.pick(l, 'Talking face beside the word', 'mouth', (('Show', True), ('Hide', False))); l.addWidget(self.note('The face’s mouth moves with the voice to show how each sound is made: lips together for m, b and p, round for oo, wide for ee.'))
        a = QPushButton('Start play time over'); a.clicked.connect(lambda: (self.k.stage.begin_timer(), self.k.stage.home(), a.setText('Play time started over'))); self.row(l, '', a); l.addWidget(self.note('Helper key: press F9 (or Page Down, as on a slide clicker) when you heard a try but the microphone did not.')); l.addStretch(); return w

    # screens
    def screens(self):
        w, l = self.page(); g = QGridLayout(); sc = QApplication.screens(); bs = []
        l.addWidget(QLabel('Play on this monitor'))
        def choose(n):
            self.s['screen'] = n; self.k.place(); QTimer.singleShot(250, self.k.reopen_panel)
        for i, s in enumerate(sc): r = s.geometry(); b = QPushButton('%d:  %s   %d × %d%s' % (i + 1, s.name(), r.width(), r.height(), '   (main)' if s is QApplication.primaryScreen() else ''), checkable=True, checked=s is self.k.target()); b.setMinimumHeight(52); b.clicked.connect(lambda _, n=s.name(): choose(n)); g.addWidget(b, i // 2, i % 2); bs.append(b)
        l.addLayout(g); self.pick(l, 'Other monitors', 'covers', (('Black', True), ('Leave as they are', False)), self.k.cover); p = QPushButton('Change PIN'); p.clicked.connect(self.k.change_pin); self.row(l, 'Grown-up PIN', p)
        t = QCheckBox('Tell me in this area'); t.setChecked(self.k.updates.on); t.toggled.connect(self.tell); self.look = QPushButton('Check now'); self.look.clicked.connect(self.look_now); self.row(l, 'New versions', t, self.look); self.upd = self.note('You have version %s.' % VERSION); l.addWidget(self.upd)
        l.addWidget(self.note('To leave the game: press Esc or click the small lock in the top right corner, then type your PIN.')); l.addStretch(); l.addWidget(self.note(NAME + ' %s. Pictures: Microsoft Fluent Emoji (MIT). Voice: made with Kokoro (Apache License 2.0). The game only goes online to ask GitHub for the newest version number, at most once a day and never while a child is playing. Nothing about you or the child is sent.' % VERSION)); return w

    # new versions
    def checked(self, version, asked, worked):
        self.look.setEnabled(True)
        if worked: self.newst.setText('Version %s is available.' % version); self.news.setVisible(bool(version))
        if asked: self.upd.setText('Could not check for a new version. Check your internet connection and try again.' if not worked else 'Version %s is available.' % version if version else 'You have the newest version, %s.' % VERSION)
    def look_now(self): self.look.setEnabled(False); self.upd.setText('Checking…'); self.k.updates.look(True)
    def skip_news(self): self.k.updates.skip(self.k.updates.known()); self.news.hide()
    def tell(self, on): self.k.updates.set_on(on); on or self.news.hide()

    # progress
    def progress(self):
        w, l = self.page(); l.addWidget(self.note('How often the player made a sound on their turn. The game cannot tell how clear a word was, so use this to see which words get the most tries, not as a score.')); self.pt = QTableWidget(0, 5); self.pt.setHorizontalHeaderLabels(['Word', 'Game', 'Times played', 'Turns with a sound', 'Last played']); self.pt.verticalHeader().hide(); self.pt.setEditTriggers(QTableWidget.NoEditTriggers); self.pt.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch); l.addWidget(self.pt); b = QPushButton('Save as a spreadsheet…'); b.clicked.connect(self.export); h = QHBoxLayout(); h.addWidget(b); self.pm = QLabel(''); h.addWidget(self.pm); h.addStretch(); l.addLayout(h); return w
    def fill_progress(self):
        d = {}
        for r in core.read_log(): q = d.setdefault((r['word'], r['game']), [0, 0, 0, '']); q[0] += 1; q[1] += r['sounds']; q[2] += r['turns']; q[3] = r['when']
        rows = sorted(d.items(), key=lambda x: x[1][3], reverse=True); self.pt.setRowCount(len(rows))
        for i, ((k, g), q) in enumerate(rows): [self.pt.setItem(i, j, QTableWidgetItem(str(v))) for j, v in enumerate((dict(self.s.items(g)).get(k, k), next(x.title for x in games.ALL if x.key == g), q[0], '%d of %d' % (q[1], q[2]), q[3]))]
    def export(self):
        f, _ = QFileDialog.getSaveFileName(self, 'Save progress', os.path.join(QDir.homePath(), 'say-it-play-it-progress.csv'), 'Spreadsheet (*.csv)', options=QFileDialog.DontUseNativeDialog)
        if not f: return
        import csv
        try:
            with open(f, 'w', newline='') as o: c = csv.writer(o); c.writerow(['When', 'Game', 'Word', 'Turns with a sound', 'Turns']); [c.writerow([r['when'], r['game'], r['word'], r['sounds'], r['turns']]) for r in core.read_log()]
            self.pm.setText('Saved to ' + f)
        except OSError as e: self.pm.setText('Could not save: %s' % e.strerror)
    def shut(self): self.stop_rec(); self.k.mic.measure = None; self.meter.stop(); self.k.mic.voice.disconnect(self.heard); self.k.updates.checked.disconnect(self.checked); self.k.mic.listen(False); self.hide(); self.deleteLater()


class Cover(QWidget):
    def __init__(self, screen):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.WindowDoesNotAcceptFocus); self.setAttribute(Qt.WA_ShowWithoutActivating); self.setStyleSheet('background:#000'); self.setCursor(Qt.BlankCursor); self.setWindowTitle(NAME + ' cover'); on_screen(self, screen)
    def closeEvent(self, e): e.ignore()


def on_screen(w, screen):
    w.winId(); w.windowHandle().setScreen(screen); w.setGeometry(screen.geometry()); w.showFullScreen()


class Kiosk(QWidget):
    def __init__(self):
        super().__init__(None, Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint); self.setWindowTitle(NAME); self.setStyleSheet(STYLE)
        self.s = Settings(); self.updates = Updates(VERSION, os.path.join(core.DATA, 'updates.json'), self); self.spk, self.mic = Speaker(self.s), Mic(self.s); self.covers, self.panel, self.pin, self.locked, self.may_close = [], None, None, False, False
        self.stage = Stage(self); self.setFocusPolicy(Qt.StrongFocus); self.place(); a = QApplication.instance()
        for sig in (a.screenAdded, a.screenRemoved, a.primaryScreenChanged): sig.connect(lambda *_: QTimer.singleShot(500, self.place))
        self.guard = QTimer(self); self.guard.timeout.connect(self.watch); self.guard.start(120)
        if self.s['pin']: self.lock()
        else: self.stage.pause(True); QTimer.singleShot(300, self.first_pin)

    def target(self): sc = QApplication.screens(); return next((s for s in sc if s.name() == self.s['screen']), QApplication.primaryScreen() or sc[0])
    def place(self):
        if self.may_close or not QApplication.screens(): return
        on_screen(self, self.target()); self.cover()
    def cover(self):
        for c in self.covers: c.hide(); c.deleteLater()
        self.covers = [Cover(s) for s in QApplication.screens() if s is not self.target()] if self.locked and self.s['covers'] else []
        self.raise_(); self.activateWindow()
    def resizeEvent(self, _):
        self.stage.setGeometry(self.rect())
        for w in (self.pin, self.panel):
            if w: w.move((self.width() - w.width()) // 2, (self.height() - w.height()) // 2)

    def lock(self): self.locked = True; self.stage.pause(False); desktop_locks(True); self.cover(); self.mic.start(); self.stage.begin_timer(); self.setFocus(); self.grabKeyboard()
    def watch(self):
        """Bring focus and the pointer back if anything pulls them away."""
        if not self.locked or self.panel or self.may_close: return
        if not self.isActiveWindow(): self.raise_(); self.activateWindow()
        if QWidget.keyboardGrabber() is not self or not self.isActiveWindow(): self.grabKeyboard()
        r, q = self.geometry(), QCursor.pos()
        if not r.contains(q): QCursor.setPos(min(max(q.x(), r.left() + 2), r.right() - 2), min(max(q.y(), r.top() + 2), r.bottom() - 2))

    # ---- PIN and panel
    def keyPressEvent(self, e):
        if self.pin: self.pin.key(e)
        elif not self.panel: self.stage.key(e)
        e.accept()
    def _pin(self, *a, **k): self.drop_pin(); self.releaseKeyboard(); self.setFocus(); self.grabKeyboard(); self.pin = Pin(self, *a, **k)
    def drop_pin(self):
        if self.pin: self.pin.hide(); self.pin.deleteLater(); self.pin = None
    def ask_pin(self):
        if self.pin or self.panel: return
        self.stage.pause(True)
        def done(v):
            if v is not None and self.s.check_pin(v): self.drop_pin(); self.open_panel(); return
            if v is not None and not self.pin.wrong(): return
            self.drop_pin(); self.stage.pause(False)
        self._pin('Grown-ups: type your PIN', done)
    def first_pin(self, after=None, cancel=False):
        def one(v):
            if v is None: self.drop_pin(); (after or (lambda: None))(); return
            def two(w):
                if w == v: self.s.set_pin(v); self.drop_pin(); (after or self.open_panel)()
                elif w is None: self.drop_pin(); (after or self.first_pin)()
                else: self.first_pin(after, cancel)
            QTimer.singleShot(0, lambda: self._pin('Type it again to be sure', two, cancel=cancel))
        self._pin('Welcome to ' + NAME + ".\nChoose a 4-digit PIN for grown-ups.\nYou'll need it to exit." if not after else 'Choose a new 4-digit PIN', one, cancel=cancel)
    def change_pin(self): self.hide_panel(); self.first_pin(self.open_panel, True)
    def open_panel(self): self.releaseKeyboard(); self.hide_panel(); self.panel = Panel(self)
    def hide_panel(self):
        if self.panel: p, self.panel = self.panel, None; p.shut()
    def reopen_panel(self):
        if self.panel: i = self.panel.tabs.currentIndex(); self.open_panel(); self.panel.tabs.setCurrentIndex(i)
    def close_panel(self):
        self.hide_panel(); self.spk.stop()
        if not self.locked: self.lock()
        else:
            if self.stage.mode == 'alldone' and not self.stage.time_up(): self.stage.mode = 'menu'
            self.stage.pause(False); self.setFocus(); self.grabKeyboard()
    def leave(self): self.may_close = True; self.close()
    def download(self):        # the game covers everything else, so it has to close first
        if update_now.can_install(): update_now.run_apart(VERSION)
        else: QDesktopServices.openUrl(QUrl(DOWNLOAD_PAGE))
        self.leave()
    def closeEvent(self, e):
        if not self.may_close: e.ignore(); return
        self.releaseKeyboard(); self.guard.stop(); self.hide_panel(); self.spk.stop(); self.mic.stop(); desktop_locks(False); [c.hide() for c in self.covers]
        try: os.remove(core.temp_clip())
        except OSError: pass
        e.accept(); QApplication.exit(0)


def keep_crash_notes():
    """If something breaks, write where in the code it happened to crash-log.txt, then close as before. No PIN, words or sound go in it."""
    import faulthandler, traceback
    path = os.path.join(core.DATA, 'crash-log.txt')
    try:
        if os.path.exists(path) and os.path.getsize(path) > 200000: os.remove(path)
        log = open(path, 'a', encoding='utf-8')
    except OSError: return
    log.write('\n--- %s started %s on %s\n' % (VERSION, time.strftime('%Y-%m-%d %H:%M:%S'), sys.platform)); log.flush()
    faulthandler.enable(log)                                    # crashes inside Qt or Windows itself
    def broke(kind, err, tb):                                   # mistakes in our own code
        log.write(kind.__name__ + '\n' + ''.join(traceback.format_tb(tb))); log.flush()
        try: desktop_locks(False)
        finally: os._exit(1)
    sys.excepthook = broke
    return log


def main():
    if '--unlock' in sys.argv:
        from PyQt5.QtCore import QCoreApplication
        a = QCoreApplication(sys.argv); desktop_locks(False); return 0
    if '--reset-pin' in sys.argv: Settings()['pin'] = ''; print('PIN cleared. Start ' + NAME + ' to choose a new one.'); return 0
    if '--version' in sys.argv: print(VERSION); return 0
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling); QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps); a = QApplication(sys.argv); a.setApplicationName(NAME); a.setDesktopFileName('sayitplayit'); a.setQuitOnLastWindowClosed(False)
    for f in ('Andika-Regular.ttf', 'Andika-Bold.ttf'): QFontDatabase.addApplicationFont(os.path.join(core.ASSETS, 'fonts', f))
    fam = QFontDatabase().families(); games.FAMILY[0] = next((f for f in ('Andika', 'Andika New Basic', 'DejaVu Sans') if f in fam), 'Sans Serif'); a.setFont(font(17, False)); ic = os.path.join(core.ASSETS, 'sayitplayit.png'); a.setWindowIcon(QIcon(ic))
    os.makedirs(core.DATA, exist_ok=True); lk = QLockFile(os.path.join(core.DATA, 'lock')); lk.setStaleLockTime(0)
    if not lk.tryLock(200): print(NAME + ' is already running.'); return 0
    notes = keep_crash_notes(); k = Kiosk(); k.show(); return a.exec_()


if __name__ == '__main__': sys.exit(main())
