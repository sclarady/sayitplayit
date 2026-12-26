"""Settings, sound in, sound out. Nothing here goes online or leaves this computer."""
import array, ctypes, hashlib, json, math, os, shutil, sys, tempfile, time, wave
from PyQt5.QtCore import QObject, QProcess, QTimer, QUrl, pyqtSignal
from words import GAMES, BEATS, PHRASES, spoken

WINDOWS = sys.platform == 'win32'
HERE = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.abspath(__file__))     # _MEIPASS: the Windows build
ASSETS = os.path.join(HERE, 'assets')
if WINDOWS:
    DATA = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), 'Say It Play It')
else:
    _share = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
    DATA = os.path.join(_share, 'sayitplayit')
    _old = os.path.join(_share, 'tux-talk')                 # the name before 1.2: keep PIN, recordings and progress
    if not os.path.exists(DATA) and os.path.isdir(_old):
        try: shutil.copytree(_old, DATA, ignore=shutil.ignore_patterns('lock*'))
        except OSError: pass
# Linux uses the system's own sound tools, which are proven there. Windows (or no such tools) uses Qt's audio.
QT_AUDIO = WINDOWS or os.environ.get('SAYITPLAYIT_AUDIO') == 'qt' or not (shutil.which('parec') or shutil.which('arecord'))
RATE = 16000


class Settings:
    START = {'cv': 'no go two hi bye', 'vc': 'up on in out eat', 'cvc': 'cat dog cup bus pig ball',
             'cvcv': 'mama dada bye-bye no-no choo-choo'}
    DEFAULT = dict(pin='', screen='', covers=True, mouth=True, sensitivity=5, gate=0, whisper=True, ears='voice', wait=8, rounds=5, volume=85, minutes=0,
                   echo=False, source='', on={}, extra={})

    def __init__(self):
        for d in ('voice', 'pics'):
            os.makedirs(os.path.join(DATA, d), exist_ok=True)
        self.path = os.path.join(DATA, 'settings.json')
        self.d = json.loads(json.dumps(self.DEFAULT))
        try:
            with open(self.path) as f:
                old = json.load(f)
            if 'gate' not in old: old['sensitivity'] = min(5, old.get('sensitivity', 5))    # before 1.1 it heard too much
            self.d.update({k: v for k, v in old.items() if k in self.DEFAULT})
        except (OSError, ValueError):
            pass
        for g, items in GAMES.items():
            self.d['on'].setdefault(g, self.START[g].split() if g in self.START else [k for k, _ in items])

    def __getitem__(self, k): return self.d[k]

    def __setitem__(self, k, v):
        self.d[k] = v
        self.save()

    def save(self):
        tmp = self.path + '.tmp'
        with open(tmp, 'w') as f:
            json.dump(self.d, f, indent=1)
        os.replace(tmp, self.path)

    @staticmethod
    def _hash(pin, salt): return hashlib.pbkdf2_hmac('sha256', pin.encode(), salt.encode(), 50000).hex()

    def set_pin(self, pin):
        salt = os.urandom(8).hex()
        self['pin'] = salt + ':' + self._hash(pin, salt)

    def check_pin(self, pin):
        salt, _, want = self['pin'].partition(':')
        return bool(want) and self._hash(pin, salt) == want

    def items(self, game):
        """All words for a game, the parent's own words last."""
        return GAMES[game] + [(k, v['text']) for k, v in self['extra'].items() if v['game'] == game]

    def active(self, game):
        on = set(self['on'][game])
        return [(k, t) for k, t in self.items(game) if k in on and voice_file(k)]

    def beats(self, key, text):
        if key in BEATS: return BEATS[key]
        if '-' in text: return tuple(text.split('-', 1))
        m = (len(text) + 1) // 2
        return text[:m], text[m:]


def everything(settings):
    """Every clip the game can say: (group, key, what it says, file name)."""
    out = [(g, k, spoken(g, k, t), k + '.wav') for g in GAMES for k, t in settings.items(g)]
    return out + [('phrases', k, t, k + '.wav') for k, t in PHRASES]


def _norm(s): return ''.join(c for c in s.lower() if c.isalnum())


def match_names(settings):
    """File name (without .wav, any case, spaces or dashes) -> keys it fills. "two.wav" fills both the number and the word."""
    m = {}
    for g, k, said, _ in everything(settings):
        for name in {k, said, said.replace('the letter ', ''), dict(settings.items(g)).get(k, said) if g != 'phrases' else said}:
            if _norm(name): m.setdefault(_norm(name), set()).add(k)
    return m


def _float_wav(src):
    """Reads a 32-bit float WAV (which Python's wave module refuses). Returns (channels, 4, rate, data) or None."""
    import struct
    try:
        with open(src, 'rb') as f: b = f.read(60 * 1024 * 1024)
    except OSError: return None
    if b[:4] != b'RIFF' or b[8:12] != b'WAVE': return None
    i, fmt, data = 12, None, None
    while i + 8 <= len(b):
        tag, n = b[i:i + 4], struct.unpack('<I', b[i + 4:i + 8])[0]
        if tag == b'fmt ': fmt = b[i + 8:i + 8 + n]
        elif tag == b'data': data = b[i + 8:i + 8 + n]
        i += 8 + n + (n & 1)
    if not fmt or data is None: return None
    tag, ch, rate, _, _, bits = struct.unpack('<HHIIHH', fmt[:16])
    if tag == 0xFFFE and len(fmt) >= 26: tag = struct.unpack('<H', fmt[24:26])[0]
    if tag != 3 or bits != 32: return None
    data = data[:len(data) // 4 * 4]
    if sys.byteorder == 'big': a = array.array('f', data); a.byteswap(); data = a.tobytes()
    return ch, 4, rate, data


def import_wav(src, key):
    """Copy a .wav into the game as this item's voice: made mono 16-bit, quiet edges trimmed, loudness evened out.
    Returns None if it worked, or a short reason it didn't."""
    try:
        with wave.open(src) as w:
            ch, width, rate, raw = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.readframes(w.getnframes())
        fl = False
    except (OSError, EOFError, wave.Error):
        got = _float_wav(src)
        if not got: return 'not a WAV file the game can read (save it as WAV)'
        ch, width, rate, raw = got; fl = True
    if fl: a = array.array('h', [max(-32768, min(32767, int(x * 32767))) for x in array.array('f', raw)])
    elif width == 1: a = array.array('h', [(b - 128) << 8 for b in raw])
    elif width == 2: a = array.array('h', raw)
    elif width == 3: a = array.array('h', [int.from_bytes(raw[i + 1:i + 3], 'little', signed=True) for i in range(0, len(raw) - 2, 3)])
    elif width == 4: a = array.array('h', [x >> 16 for x in array.array('i', raw)])
    else: return 'an unusual WAV format (save it as 16-bit PCM)'
    if sys.byteorder == 'big' and width in (2, 4): a.byteswap()
    if ch > 1: a = array.array('h', [sum(a[i:i + ch]) // ch for i in range(0, len(a) - ch + 1, ch)])
    if len(a) < rate // 10: return 'too short'
    if len(a) > rate * 8: return 'longer than 8 seconds (trim it to just the word)'
    n = max(1, rate // 100); pk = [max(map(abs, a[i:i + n])) for i in range(0, len(a) - n + 1, n)]
    if max(pk) < 300: return 'almost silent'
    hot = [i for i, v in enumerate(pk) if v > max(pk) * .06]
    a = a[max(0, hot[0] - 3) * n:min(len(a), (hot[-1] + 10) * n)]
    g = min(26000 / max(1, max(map(abs, a))), 20)
    out = own_voice(key)
    with wave.open(out + '.tmp', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        b = array.array('h', [max(-32768, min(32767, int(x * g))) for x in a])
        if sys.byteorder == 'big': b.byteswap()
        w.writeframes(b.tobytes())
    os.replace(out + '.tmp', out)
    return None


def own_voice(key): return os.path.join(DATA, 'voice', key + '.wav')


def voice_file(key, slow=False):
    if os.path.exists(own_voice(key)): return own_voice(key)
    p = os.path.join(ASSETS, 'slow' if slow else 'voice', key + '.wav')
    return p if os.path.exists(p) else None


def pic_file(key):
    for p in (os.path.join(DATA, 'pics', key + '.png'), os.path.join(ASSETS, 'pics', key + '.png')):
        if os.path.exists(p): return p


def log_turn(game, key, heard, shown):
    with open(os.path.join(DATA, 'progress.jsonl'), 'a') as f:
        f.write(json.dumps(dict(when=time.strftime('%Y-%m-%d %H:%M'), game=game, word=key, sounds=heard, turns=shown)) + '\n')


def read_log():
    out = []
    try:
        with open(os.path.join(DATA, 'progress.jsonl')) as f:
            for line in f:
                try: out.append(json.loads(line))
                except ValueError: pass
    except OSError: pass
    return out


class Speaker(QObject):
    """Plays one thing at a time, then calls back."""
    def __init__(self, settings):
        super().__init__()
        self.s, self.proc, self.then = settings, None, None
        self.busy, self.ended = False, 0.0

    def stop(self):
        self.then = None
        p, self.proc, self.busy = self.proc, None, False
        if p is None: return
        p.blockSignals(True)
        if isinstance(p, QProcess): p.kill(); p.waitForFinished(300)
        else: p.stop()
        p.deleteLater()

    def play(self, path, then=None):
        self.stop()
        self.busy, self.then = True, then
        vol = self.s['volume'] / 100
        if path and QT_AUDIO: self._qt(path, vol); return
        if path and shutil.which('paplay'): cmd = ['paplay', '--volume=%d' % (65536 * vol), path]
        elif path and shutil.which('pw-play'): cmd = ['pw-play', '--volume=%.2f' % vol, path]
        elif path and shutil.which('aplay'): cmd = ['aplay', '-q', path]
        else:
            QTimer.singleShot(700, self._done); return
        p = self.proc = QProcess(self)
        p.finished.connect(lambda *_: self._done(p))
        p.errorOccurred.connect(lambda *_: self._done(p))
        p.start(cmd[0], cmd[1:])
        QTimer.singleShot(9000, lambda: self.proc is p and p.kill())   # never hang on a stuck sound server

    def _qt(self, path, vol):
        try:
            from PyQt5.QtMultimedia import QSoundEffect
        except ImportError:
            QTimer.singleShot(700, self._done); return
        e = self.proc = QSoundEffect(self)
        started = [False]
        def changed():
            if e.isPlaying(): started[0] = True
            elif started[0]: self._done(e)
        def status():
            if e.status() == QSoundEffect.Error: self._done(e)
        e.playingChanged.connect(changed); e.statusChanged.connect(status)
        e.setVolume(vol); e.setSource(QUrl.fromLocalFile(path)); e.play()
        try:
            with wave.open(path) as w: secs = w.getnframes() / w.getframerate()
        except (OSError, EOFError, wave.Error): secs = 8.5
        QTimer.singleShot(int(secs * 1000) + 250, lambda: self._done(e))   # the clip's own length: don't wait on the sound card

    def _done(self, p=None):
        if p is not self.proc or not self.busy: return
        self.proc, self.busy, self.ended = None, False, time.monotonic()
        if p:
            p.blockSignals(True); p.deleteLater()
        cb, self.then = self.then, None
        if cb: cb()


class Convert:
    """Turns whatever the sound card gives (rate, channels, sample type) into 16 kHz mono 16-bit."""
    def __init__(self, fmt):
        from PyQt5.QtMultimedia import QAudioFormat
        self.rate, self.ch, self.bits = fmt.sampleRate(), max(1, fmt.channelCount()), fmt.sampleSize()
        self.float = fmt.sampleType() == QAudioFormat.Float
        self.step, self.pos = self.rate / RATE, 0.0
        self.width = self.bits // 8 * self.ch
        self.rest = b''

    def __call__(self, data):
        data = self.rest + data; n = len(data) - len(data) % self.width; data, self.rest = data[:n], data[n:]
        if self.bits == 16 and not self.float: a = array.array('h', data)
        elif self.bits == 32 and self.float: a = array.array('f', data); a = array.array('h', [max(-32768, min(32767, int(x * 32767))) for x in a])
        elif self.bits == 32: a = array.array('i', data); a = array.array('h', [x >> 16 for x in a])
        elif self.bits == 8: a = array.array('h', [(x - 128) << 8 for x in data])
        else: return b''
        if self.ch > 1: a = a[::self.ch]
        if self.rate == RATE: return a.tobytes()
        out, pos = array.array('h'), self.pos
        while pos < len(a): out.append(a[int(pos)]); pos += self.step
        self.pos = pos - len(a)
        return out.tobytes()


class WinMic(QObject):
    """The microphone on Windows, read straight from Windows (waveIn). Qt 5's own reader crashed when the grown-ups' area opened.
    Windows fills the buffers in turn; a timer picks up the full ones. If the game is busy for a moment, sound is skipped, nothing breaks."""
    COUNT, SIZE = 16, RATE // 25 * 2            # 16 buffers of 40 ms
    DONE = 1                                    # WHDR_DONE

    class Format(ctypes.Structure):
        _pack_ = 1
        _fields_ = [('tag', ctypes.c_uint16), ('channels', ctypes.c_uint16), ('rate', ctypes.c_uint32), ('bytes', ctypes.c_uint32),
                    ('align', ctypes.c_uint16), ('bits', ctypes.c_uint16), ('extra', ctypes.c_uint16)]

    class Header(ctypes.Structure):
        _fields_ = [('data', ctypes.c_void_p), ('length', ctypes.c_uint32), ('recorded', ctypes.c_uint32), ('user', ctypes.c_size_t),
                    ('flags', ctypes.c_uint32), ('loops', ctypes.c_uint32), ('next', ctypes.c_void_p), ('reserved', ctypes.c_size_t)]

    class Caps(ctypes.Structure):
        _pack_ = 1
        _fields_ = [('maker', ctypes.c_uint16), ('product', ctypes.c_uint16), ('version', ctypes.c_uint32), ('name', ctypes.c_uint16 * 32),
                    ('formats', ctypes.c_uint32), ('channels', ctypes.c_uint16), ('reserved', ctypes.c_uint16)]

    _lib = None

    @classmethod
    def lib(cls):
        if cls._lib is None:
            w = ctypes.WinDLL('winmm'); u, vp, hp = ctypes.c_uint, ctypes.c_void_p, ctypes.POINTER(cls.Header)
            for name, args in (('waveInGetNumDevs', []), ('waveInGetDevCapsW', [ctypes.c_size_t, ctypes.POINTER(cls.Caps), u]),
                               ('waveInOpen', [ctypes.POINTER(vp), u, ctypes.POINTER(cls.Format), ctypes.c_size_t, ctypes.c_size_t, ctypes.c_uint32]),
                               ('waveInPrepareHeader', [vp, hp, u]), ('waveInUnprepareHeader', [vp, hp, u]), ('waveInAddBuffer', [vp, hp, u]),
                               ('waveInStart', [vp]), ('waveInReset', [vp]), ('waveInClose', [vp])):
                fn = getattr(w, name); fn.argtypes, fn.restype = args, u
            cls._lib = w
        return cls._lib

    @classmethod
    def names(cls):
        """Every microphone, in Windows' own order. Windows cuts these names at 31 letters."""
        out = []
        for i in range(cls.lib().waveInGetNumDevs()):
            c = cls.Caps(); bad = cls.lib().waveInGetDevCapsW(i, ctypes.byref(c), ctypes.sizeof(c))
            out.append('' if bad else bytes(c.name).decode('utf-16-le', 'replace').split('\0')[0])
        return out

    def __init__(self, parent, got, lost):
        super().__init__(parent); self.got, self.lost, self.h, self.heads, self.at = got, lost, None, [], 0
        self.timer = QTimer(self); self.timer.timeout.connect(self.poll)

    def start(self, number=None):
        """number: a place in names(), or None for Windows' default microphone."""
        w = self.lib(); f = self.Format(1, 1, RATE, RATE * 2, 2, 16, 0); h = ctypes.c_void_p()
        dev, flag = (0xFFFFFFFF, 0) if number is None else (number, 4)      # 4: let Windows convert to our rate
        if w.waveInOpen(ctypes.byref(h), dev, ctypes.byref(f), 0, 0, flag): return False
        self.h = h
        for _ in range(self.COUNT):
            mem = ctypes.create_string_buffer(self.SIZE); q = self.Header(data=ctypes.addressof(mem), length=self.SIZE)
            self.heads.append((q, mem))                                     # both kept until stop(): Windows writes into them
            if w.waveInPrepareHeader(h, ctypes.byref(q), ctypes.sizeof(q)) or w.waveInAddBuffer(h, ctypes.byref(q), ctypes.sizeof(q)): self.stop(); return False
        if w.waveInStart(h): self.stop(); return False
        self.last = time.monotonic(); self.timer.start(20); return True

    def poll(self):
        out = []
        for _ in range(self.COUNT):
            q, mem = self.heads[self.at]
            if not q.flags & self.DONE: break
            out.append(mem.raw[:q.recorded]); self.at = (self.at + 1) % self.COUNT
            q.flags &= ~self.DONE; q.recorded = 0
            if self.lib().waveInAddBuffer(self.h, ctypes.byref(q), ctypes.sizeof(q)): self.lost(self); return     # unplugged
        if out: self.last = time.monotonic(); self.got(self, b''.join(out))
        elif time.monotonic() - self.last > 3: self.lost(self)

    def stop(self):
        self.timer.stop(); h, self.h = self.h, None
        if not h: return
        w = self.lib(); w.waveInReset(h)                                    # Windows hands every buffer back
        for q, _ in self.heads: w.waveInUnprepareHeader(h, ctypes.byref(q), ctypes.sizeof(q))
        w.waveInClose(h); self.heads = []; self.at = 0


class Mic(QObject):
    """Listens for a voice. It never scores how a word was said: any real try counts."""
    voice = pyqtSignal(bytes)
    problem = pyqtSignal()
    FRAME = RATE // 50 * 2          # 20 ms of 16-bit sound

    def __init__(self, settings):
        super().__init__()
        self.s, self.proc, self.level, self.listening = settings, None, 0.0, False
        self.floor, self.buf, self.ok, self.tries = 120.0, b'', False, 0
        self.record = self.measure = None
        self.calm, self.why = 0, ('', 0.0)          # why the last sound did not count, and when
        self.rms, self.hp = 0.0, [0.0] * 4
        self._reset()

    def _reset(self):
        self.pre, self.clip, self.loud, self.voiced, self.quiet, self.peak = [], [], [], [], 0, 0.0

    @staticmethod
    def sources():
        if WINDOWS: return list(dict.fromkeys(n for n in WinMic.names() if n))
        if QT_AUDIO:
            try:
                from PyQt5.QtMultimedia import QAudio, QAudioDeviceInfo
                return list(dict.fromkeys(d.deviceName() for d in QAudioDeviceInfo.availableDevices(QAudio.AudioInput)))
            except ImportError: return []
        p = QProcess(); p.start('pactl', ['list', 'short', 'sources']); p.waitForFinished(1500)
        rows = [l.split('\t') for l in bytes(p.readAllStandardOutput()).decode(errors='replace').splitlines()]
        return [r[1] for r in rows if len(r) > 1 and not r[1].endswith('.monitor')]

    def start(self):
        if self.proc: return
        src = self.s['source']
        if WINDOWS: self._win(src); return
        if QT_AUDIO: self._qt(src); return
        if shutil.which('parec'):
            cmd = ['parec', '--raw', '--format=s16le', '--rate=%d' % RATE, '--channels=1', '--latency-msec=40'] + (['--device=' + src] if src else [])
        elif shutil.which('arecord'): cmd = ['arecord', '-q', '-t', 'raw', '-f', 'S16_LE', '-r', str(RATE), '-c', '1']
        else:
            self.problem.emit(); return
        p = self.proc = QProcess(self)
        p.readyReadStandardOutput.connect(self._read)
        p.finished.connect(lambda *_: self._lost(p)); p.errorOccurred.connect(lambda *_: self._lost(p))
        p.start(cmd[0], cmd[1:])

    def _lost(self, p):
        if p is not self.proc: return
        self.proc, self.ok, self.level = None, False, 0.0
        if not isinstance(p, QProcess): p.blockSignals(True); p.stop(); p.deleteLater()
        self.tries += 1
        self.problem.emit()
        QTimer.singleShot(min(1000 * self.tries, 8000), self.start)     # microphone unplugged: keep trying

    def _win(self, src):
        number = next((i for i, n in enumerate(WinMic.names()) if n and src.startswith(n)), None) if src else None
        p = self.proc = WinMic(self, self._got, self._lost)
        if not p.start(number): self._lost(p)

    def _got(self, p, data):
        if p is not self.proc: return
        self.buf += data
        while len(self.buf) >= self.FRAME and self.proc is p:
            frame, self.buf = self.buf[:self.FRAME], self.buf[self.FRAME:]; self._frame(frame)

    def _qt(self, src):
        try:
            from PyQt5.QtMultimedia import QAudio, QAudioDeviceInfo, QAudioFormat, QAudioInput
        except ImportError:
            self.problem.emit(); return
        dev = next((d for d in QAudioDeviceInfo.availableDevices(QAudio.AudioInput) if d.deviceName() == src), None) if src else None
        dev = dev or QAudioDeviceInfo.defaultInputDevice()
        if dev.isNull():
            self.proc = None; self.tries += 1; self.problem.emit(); QTimer.singleShot(min(1000 * self.tries, 8000), self.start); return
        f = QAudioFormat(); f.setSampleRate(RATE); f.setChannelCount(1); f.setSampleSize(16); f.setCodec('audio/pcm')
        f.setByteOrder(QAudioFormat.LittleEndian); f.setSampleType(QAudioFormat.SignedInt)
        if not dev.isFormatSupported(f): f = dev.nearestFormat(f)
        p = self.proc = QAudioInput(dev, f, self); p.setBufferSize(RATE // 5 * 2 * f.channelCount())
        conv = Convert(f); io = p.start()
        if io is None or p.error() != QAudio.NoError: self._lost(p); return
        def read():
            if self.proc is p:
                self.buf += conv(bytes(io.readAll()))
                while len(self.buf) >= self.FRAME:
                    frame, self.buf = self.buf[:self.FRAME], self.buf[self.FRAME:]; self._frame(frame)
        io.readyRead.connect(read)
        p.stateChanged.connect(lambda st: st == QAudio.StoppedState and p.error() != QAudio.NoError and self._lost(p))

    def stop(self):
        p, self.proc, self.ok, self.level = self.proc, None, False, 0.0
        if p is None: return
        p.blockSignals(True)
        if isinstance(p, QProcess): p.kill(); p.waitForFinished(300)
        else: p.stop()
        p.deleteLater()

    def listen(self, on):
        self.listening = on
        self._reset()

    def threshold(self):
        """How loud a sound must be to count. The room check sets it; the slider nudges it."""
        n = self.s['sensitivity']                   # 1 (only loud) .. 10 (very quiet voices)
        if self.s['gate']: return max(self.s['gate'] * 1.22 ** (5 - n), self.floor * 1.5, 40)
        return max(self.floor * (1.8 + (10 - n) * .35), 1300 * .72 ** n + 60)

    @staticmethod
    def find_gate(room, voice):
        """From the loudness of the room and of a voice, pick a line between them. 0 = too close to tell apart."""
        if len(room) < 50 or len(voice) < 50: return 0
        sm = lambda v: sorted(sum(v[i:i + 3]) / 3 for i in range(len(v) - 2))
        lo = max(25, sm(room)[int(len(room) * .985) - 3]); top = sm(voice)[-max(8, len(voice) // 12):]; hi = top[len(top) // 2]
        return 0 if hi < lo * 1.7 else max(lo * 1.25, lo * (hi / lo) ** .45)

    def _read(self):
        if not self.proc: return
        self.buf += bytes(self.proc.readAllStandardOutput())
        while len(self.buf) >= self.FRAME:
            frame, self.buf = self.buf[:self.FRAME], self.buf[self.FRAME:]
            self._frame(frame)

    @staticmethod
    def hum(a):
        """How much a sound repeats at voice pitch (0-1). Voices do; rustles, taps, water and rumble do not."""
        b = [a[i] + a[i + 1] + a[i + 2] + a[i + 3] for i in range(0, len(a) - 3, 4)]; n = len(b); m = sum(b) / n; b = [x - m for x in b]
        best, dipped = 0, False
        for lag in range(3, 48):        # about 85-550 Hz
            x, y = b[:n - lag], b[lag:]
            d = math.sqrt(sum(i * i for i in x) * sum(i * i for i in y))
            c = sum(i * j for i, j in zip(x, y)) / d if d else 0
            if c < .35: dipped = True   # a real pitch fades, then comes back; rumble never fades
            elif dipped and c > best: best = c
        return best

    def clean(self, a):
        """Take out low rumble (traffic, fans, desk bumps) before judging a sound."""
        x1, y1, x2, y2 = self.hp; out = []; k = .945        # about 140 Hz, twice
        for x in a:
            y1 = k * (y1 + x - x1); x1 = x
            y2 = k * (y2 + y1 - x2); x2 = y1; out.append(y2)
        self.hp = [x1, y1, x2, y2]
        return out

    def _frame(self, frame):
        self.ok, self.tries = True, 0
        a = self.clean(array.array('h', frame))
        rms = self.rms = math.sqrt(sum(x * x for x in a) / len(a))
        if self.measure is not None: self.measure.append(rms)
        last, self.was = getattr(self, 'was', a), a
        if self.record is not None:
            self.record.append(frame)
        th = self.threshold()
        self.level += (min(1.0, max(0.0, (rms - th * .9) / (th * 5))) - self.level) * .45     # the rings move only for a sound loud enough to count
        if rms < self.floor: self.floor += (rms - self.floor) * .1
        elif rms < th or not self.listening: self.floor += (min(rms, 1500) - self.floor) * .004
        else: self.floor += (min(rms, 1500) - self.floor) * .0008
        self.floor = max(self.floor, 15); self.calm = self.calm + 1 if rms < th else 0
        if not self.listening: return
        # A sound has to cross the line to start. After that its softer parts count too, down to a little below the line.
        if rms > (min(th, max(th * .6, self.floor * 1.5)) if self.clip else th):
            self.loud.append(rms); self.quiet = 0; self.peak = max(self.peak, rms)
            if self.hum(last + a) > .6: self.voiced.append(rms)
            self.clip.append(frame)
        elif self.clip:
            self.quiet += 1; self.clip.append(frame)
        self.pre = (self.pre + [frame])[-12:]
        if self.clip and (self.quiet >= 16 or len(self.clip) > 200):
            # 0.1 s of voice that holds its loudness (a tap or knock rings, but fades at once), and voice for a fair share
            # of the sound. Four seconds without a break is a TV, not a try.
            ok = sum(v > self.peak * .4 for v in self.voiced) >= 5 and len(self.voiced) >= len(self.loud) * .3 and len(self.clip) <= 200
            # A whisper or "sss" has no voice in it. A whispered "six" lasts only 0.25 s, so ask for 0.2 s of sound that holds.
            if self.s['whisper'] and len(self.loud) >= 10 and sum(v > self.peak * .4 for v in self.loud) >= 6 and len(self.clip) <= 200: ok = True
            if not ok:
                self.why = ('Too long without a pause' if len(self.clip) > 200 else 'Too short to count' if len(self.loud) < 10 or self.s['whisper']
                            else 'Sounds like a whisper or a noise' if len(self.voiced) < len(self.loud) * .3 else 'Too short to count', time.monotonic())
            clip = b''.join(self.clip)
            self._reset()
            if ok:
                self.listening = False
                self.voice.emit(clip)


def save_wav(path, raw, trim=True):
    a = array.array('h', raw)
    if trim and a:
        n = RATE // 100; pk = [max(map(abs, a[i:i + n])) for i in range(0, len(a) - n, n)]
        if not pk or max(pk) < 250: return False
        hot = [i for i, v in enumerate(pk) if v > max(pk) * .09]
        a = a[max(0, hot[0] - 5) * n:(hot[-1] + 12) * n]
    if not a: return False
    g = min(27000 / max(1, max(map(abs, a))), 30)
    with wave.open(path + '.tmp', 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(array.array('h', [max(-32768, min(32767, int(x * g))) for x in a]).tobytes())
    os.replace(path + '.tmp', path)
    return True


def temp_clip():
    """The player's voice for "play it back": kept in memory storage, overwritten each time, deleted on exit."""
    d = os.environ.get('XDG_RUNTIME_DIR') or tempfile.gettempdir()
    return os.path.join(d, 'sayitplayit-%d.wav' % os.getpid())
