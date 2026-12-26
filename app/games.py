"""The seven games. Every one works the same way underneath:
see it -> hear it -> their turn -> ANY sound makes something happen -> hear it again."""
import math, random
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainterPath, QPen, QPixmap, QPolygonF, QTransform
from core import pic_file
from words import COLOR, PRAISE

W, H = 1600, 900
INK = QColor('#25303B')
FOAM = ['#E23B35', '#2F7DE1', '#2FA85A', '#FF8A2B', '#8A4FD0', '#E0559B']
FAMILY = ['Andika']
_pix = {}


def forget_pics(): _pix.clear()


def pixmap(key):
    if key not in _pix:
        f = pic_file(key); _pix[key] = QPixmap(f) if f else None
    return _pix[key]


def pic(p, key, cx, cy, size, rot=0, alpha=1.0):
    pm = pixmap(key)
    if not pm or pm.isNull(): return False
    s = size / max(pm.width(), pm.height())
    p.save(); p.setOpacity(p.opacity() * alpha); p.translate(cx, cy); p.rotate(rot); p.scale(s, s)
    p.drawPixmap(QPointF(-pm.width() / 2, -pm.height() / 2), pm); p.restore()
    return True


def font(size, bold=True):
    f = QFont(FAMILY[0]); f.setPixelSize(max(1, int(size))); f.setBold(bold); return f


def text(p, s, cx, cy, size, color=INK, w=1600, bold=True):
    f = font(size, bold); p.setFont(f)
    from PyQt5.QtGui import QFontMetricsF
    tw = QFontMetricsF(f).horizontalAdvance(s)
    if tw > w: p.setFont(font(size * w / tw, bold))
    p.setPen(QColor(color)); p.drawText(QRectF(cx - 1000, cy - size, 2000, size * 2), Qt.AlignCenter, s)


def box(p, x, y, w, h, r=24, fill='#fff', line=INK, lw=5):
    p.setPen(QPen(QColor(line), lw) if lw else Qt.NoPen); p.setBrush(QColor(fill)); p.drawRoundedRect(QRectF(x, y, w, h), r, r)


def dot(p, x, y, r, fill, line=None, lw=5):
    p.setPen(QPen(QColor(line), lw) if line else Qt.NoPen); p.setBrush(QColor(fill)); p.drawEllipse(QPointF(x, y), r, r)


def foam(p, s, cx, cy, size, color, rot=0, alpha=1.0, line=False):
    """A chunky foam letter. line=True: letters side by side share one writing line, so p and g hang below it."""
    path = QPainterPath(); f = font(size); path.addText(0, 0, f, s); b = path.boundingRect()
    if line: q = QPainterPath(); q.addText(0, 0, f, 'dp'); r = q.boundingRect(); b = QRectF(b.x(), r.y(), b.width(), r.height())
    p.save(); p.setOpacity(p.opacity() * alpha); p.translate(cx, cy); p.rotate(rot); p.translate(-b.center())
    c = QColor(color); d = size * .035
    for i in (3, 2, 1):
        p.setPen(QPen(c.darker(150), size * .05, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(c.darker(150)); p.drawPath(path.translated(d * i / 2, d * i / 2))
    p.setPen(QPen(c, size * .05, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(c); p.drawPath(path); p.restore()


def ease(t): t = max(0, min(1, t)); return t * t * (3 - 2 * t)
def bounce(t): t = max(0, min(1, t)); return 1 - abs(math.cos(t * math.pi * 1.5)) * (1 - t)
def mix(a, b, t): return a + (b - a) * t


def sky(p, top='#BFE6FF', low='#F1FAFF', ground='#9BD17F', gy=740):
    g = QLinearGradient(0, 0, 0, gy); g.setColorAt(0, QColor(top)); g.setColorAt(1, QColor(low)); p.fillRect(QRectF(-2000, -1000, 6000, 3000), QColor(top))
    p.fillRect(QRectF(-2000, 0, 6000, gy), QBrush(g))
    if ground: p.fillRect(QRectF(-2000, gy, 6000, 2000), QColor(ground))


def cloud(p, x, y, s=1):
    for dx, dy, r in ((-50, 10, 34), (0, -8, 48), (52, 10, 36), (10, 18, 40)): dot(p, x + dx * s, y + dy * s, r * s, '#fff')


def gear(p, x, y, r, ang, color, teeth=10):
    path = QPainterPath()
    for i in range(teeth * 4):
        a = ang + i * math.pi * 2 / (teeth * 4); rr = r if i % 4 in (0, 1) else r * .8
        q = QPointF(x + rr * math.cos(a), y + rr * math.sin(a)); path.moveTo(q) if i == 0 else path.lineTo(q)
    path.closeSubpath(); p.setPen(QPen(INK, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(QColor(color)); p.drawPath(path); dot(p, x, y, r * .3, '#fff', INK)
    for i in range(4):
        a = ang + i * math.pi / 2; dot(p, x + r * .52 * math.cos(a), y + r * .52 * math.sin(a), r * .09, INK)


class Bits:
    """Confetti, steam, splashes."""
    def __init__(self): self.b = []
    def add(self, n, x, y, colors, speed=420, up=300, size=12, grav=700, life=1.4, shape='box', spread=20):
        for _ in range(n):
            a = random.uniform(0, math.tau); v = random.uniform(.2, 1) * speed
            self.b.append([x + random.uniform(-spread, spread), y + random.uniform(-spread, spread), math.cos(a) * v, math.sin(a) * v - up, life * random.uniform(.6, 1), size * random.uniform(.6, 1.3), random.choice(colors), grav, shape, random.uniform(0, 360)])
        self.b = self.b[-420:]
    def party(self, x=800, y=360, n=90): self.add(n, x, y, FOAM + ['#FFD23F'], 620, 380, 15, 800, 2.0, 'box', 60)
    def tick(self, dt):
        for q in self.b: q[0] += q[2] * dt; q[1] += q[3] * dt; q[3] += q[7] * dt; q[4] -= dt; q[9] += 260 * dt
        self.b = [q for q in self.b if q[4] > 0]
    def draw(self, p):
        for x, y, _, _, l, s, c, g, sh, a in self.b:
            p.setOpacity(min(1, l * 2)); p.setPen(Qt.NoPen); p.setBrush(QColor(c))
            if sh == 'box': p.save(); p.translate(x, y); p.rotate(a); p.drawRect(QRectF(-s / 2, -s / 3, s, s * .66)); p.restore()
            else:
                if g < 0: s *= 2.2 - l
                p.drawEllipse(QPointF(x, y), s, s)
        p.setOpacity(1)


class Game:
    key = ''; title = ''; tries = 3; ear = (800, 822); card = (800, 165)
    card_m = (665, 165); mouth_at = (1145, 165); mouth_size = 250       # card and talking mouth side by side

    def mouth_spot(self): return self.mouth_at if self.app.s['mouth'] else None

    def __init__(self, app, items, rounds):
        self.app, self.bits, self.clock = app, Bits(), 0.0
        pool = items[:]; random.shuffle(pool)
        self.queue = (pool * (rounds // len(pool) + 1))[:rounds]
        self.total, self.n, self.phase, self.t, self.prog = len(self.queue), -1, '', 0.0, 0.0
        self.next_item()

    # ---- the flow shared by every game
    def next_item(self):
        self.n += 1
        if self.n >= self.total: self.set('over'); self.app.game_over(); return
        self.item, self.label = self.queue[self.n]
        self.step = self.silent = self.heard = 0; self.prog = 0.0
        self.setup(); self.set('intro')

    def set(self, phase): self.phase, self.t = phase, 0.0

    def ready(self): self.model()

    def model(self, slow=False):
        self.set('model'); self.app.say(self.item, slow, self.listen)

    def listen(self): self.set('listen'); self.app.open_ears()

    def voice(self, clip=None):
        """The player made a sound (or a grown-up pressed the helper key)."""
        if self.phase == 'listen': self.heard += 1; self.go(clip)

    def go(self, clip=None):
        self.app.close_ears(); self.silent = 0; self.set('act'); self.audio = False; self.begin(self.step)
        self.act_sound(clip)

    def act_sound(self, clip):
        self.app.say_back(clip, self.item, self.audio_done)

    def audio_done(self): self.audio = True

    def tick(self, dt):
        self.clock += dt; self.t += dt; self.bits.tick(dt); self.update(dt)
        if self.phase == 'intro' and self.t > .8: self.ready()
        elif self.phase == 'listen' and self.t > self.app.s['wait'] and not self.app.hearing():
            self.app.close_ears(); self.silent += 1
            if self.silent < 2: self.model(slow=True)
            else: self.go()                     # no sound is fine too: show how it works
        elif self.phase == 'act':
            d = self.length(self.step); self.prog = min(1, self.t / d)
            if self.t >= d and self.audio:
                self.step += 1; self.prog = 0.0
                if self.step >= self.tries:
                    self.set('cheer'); self.audio = False; self.app.log(self.key, self.item, self.heard, self.tries)
                    self.app.say(random.choice(PRAISE) if self.heard else 'wow', False, self.audio_done)
                else: self.again()
        elif self.phase == 'cheer' and self.t > 1.3 and self.audio: self.next_item()

    def again(self): self.listen()

    def tap(self, x, y):
        """Touching the picture says the word again, as often as wanted."""
        if self.phase == 'listen': self.app.close_ears(); self.model()

    def drag(self, x, y): pass
    def drop(self, x, y): pass
    def typed(self, ch): pass

    # ---- what each game changes
    def setup(self): pass
    def begin(self, step): pass
    def length(self, step): return 1.6
    def update(self, dt): pass
    def back(self, p): sky(p)
    def draw(self, p): pass

    def draw_card(self, p, cx=None, cy=None, w=620, h=230):
        cx, cy = (cx, cy) if cx else (self.card_m if self.app.s['mouth'] else self.card)
        k = 1 + (.05 * math.sin(min(1, self.t * 2) * math.pi) if self.phase in ('model', 'act') else 0)
        p.save(); p.translate(cx, cy); p.scale(k, k)
        box(p, -w / 2, -h / 2, w, h, 36, '#fff', '#F5A623' if self.phase == 'model' else INK, 7)
        if pic(p, self.item, -w / 2 + 130, 0, 185): text(p, self.label, 118, 2, 100, w=w - 280)
        else: text(p, self.label, 0, 2, 120, w=w - 60)
        p.restore()


class Car(Game):
    key = 'cv'; title = 'Go Car'
    def setup(self):
        r = self.road = QPainterPath(); r.moveTo(130, 419); r.lineTo(210, 419); r.cubicTo(420, 419, 500, 757, 690, 757); r.cubicTo(790, 757, 845, 732, 915, 656)
        self.col = random.choice(FOAM); self.boom = False; self.flags = []
    def length(self, s): return 2.1
    def back(self, p):
        sky(p); cloud(p, 180, 150); cloud(p, 1340, 110, 1.2); cloud(p, 1500, 300, .8)
        r = QPainterPath(); r.moveTo(40, 424); r.lineTo(210, 424); r.cubicTo(420, 424, 500, 762, 690, 762); r.cubicTo(790, 762, 850, 735, 925, 655); r.lineTo(925, 800); r.lineTo(40, 800); r.closeSubpath()
        p.setPen(QPen(INK, 6)); p.setBrush(QColor('#F7B267')); p.drawPath(r)
        p.setPen(QPen(QColor('#E08E3C'), 8))
        for x in range(90, 420, 80): p.drawLine(QPointF(x, 470 + max(0, x - 230) * .9), QPointF(x, 790))
        p.fillRect(QRectF(-2000, 790, 6000, 400), QColor('#7FBF63'))
    def where(self, t):
        land = (1150, 1290, 1600)[self.step if self.step < 3 else 2]
        if t < .5:
            u = min(1, (t / .5) ** 1.8); q = self.road.pointAtPercent(u); return q.x(), q.y(), -self.road.angleAtPercent(min(.999, u))
        u = (t - .5) / .5; x = mix(915, land, u); hgt = (150, 220, 250)[min(2, self.step)]
        y = mix(656, 787, u) - hgt * 4 * u * (1 - u); return x, y, mix(-38, 24, u)
    def update(self, dt):
        if self.phase == 'act' and self.prog > .5 and random.random() < .5: x, y, _ = self.where(self.prog); self.bits.add(1, x - 50, y, ['#fff', '#E8EEF2'], 30, 10, 12, -40, .7, 'o')
        if self.phase == 'act' and self.step == 2 and self.prog > .83 and not self.boom: self.boom = True; self.bits.party(1390, 620)
        if self.phase == 'act' and self.prog >= 1 and len(self.flags) <= self.step < 2: self.flags.append((1150, 1290)[self.step]); self.bits.add(16, self.flags[-1], 770, ['#E3C08A', '#C99B5B'], 200, 160, 9, 600, .8, 'o')
    def draw(self, p):
        for i, x in enumerate(self.flags):
            p.setPen(QPen(INK, 6)); p.drawLine(QPointF(x, 790), QPointF(x, 690)); p.setPen(Qt.NoPen); p.setBrush(QColor(FOAM[i + 1])); p.drawPolygon(QPolygonF([QPointF(x, 690), QPointF(x + 56, 710), QPointF(x, 732)]))
        for i, (dx, dy) in enumerate([(0, 0), (62, 0), (124, 0), (31, -62), (93, -62), (62, -124)]):
            k = max(0, (self.prog - .83) * 5) if self.boom and self.phase == 'act' else (1 if self.boom else 0)
            p.save(); p.setOpacity(1 - .75 * min(1, k)); p.translate(1370 + dx + k * (60 + i * 37), 760 + dy - math.sin(min(1, k) * math.pi) * (90 + 30 * i)); p.rotate(k * (80 + 50 * i)); box(p, -30, -30, 60, 60, 8, FOAM[i], INK, 4); p.restore()
        x, y, a = self.where(self.prog if self.phase == 'act' else 0)
        if self.phase == 'listen': x += math.sin(self.clock * 30) * 2 + self.app.level() * 22
        p.save(); p.translate(x, y); p.rotate(a)
        b = QPainterPath(); b.moveTo(-72, -14); b.lineTo(-66, -44); b.lineTo(-36, -50); b.lineTo(-14, -82); b.lineTo(30, -82); b.lineTo(52, -48); b.lineTo(76, -40); b.lineTo(78, -14); b.closeSubpath()
        p.setPen(QPen(INK, 5, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(QColor(self.col)); p.drawPath(b); p.setBrush(QColor('#DDF3FF')); p.drawPolygon(QPolygonF([QPointF(-22, -50), QPointF(-8, -73), QPointF(24, -73), QPointF(38, -50)]))
        for wx in (-42, 46): dot(p, wx, -14, 17, '#3A4550', INK, 4); dot(p, wx, -14, 6, '#fff')
        p.restore(); self.draw_card(p)


class Balloon(Game):
    key = 'vc'; title = 'Balloon Up'; card = (420, 300); card_m = (345, 300); mouth_at = (790, 300)
    Y = (690, 535, 380, 225)
    def setup(self): self.col = random.choice(FOAM); self.y = self.Y[0]; self.popped = False
    def back(self, p):
        sky(p, '#8FD0FF', '#E6F6FF'); [cloud(p, x, y, s) for x, y, s in ((900, 420, 1), (1460, 560, 1.1), (1420, 250, .8), (170, 90, 1), (640, 620, .8))]
        dot(p, 1500, 90, 60, '#FFD23F')
    def update(self, dt):
        if self.phase == 'act':
            self.y = mix(self.Y[self.step], self.Y[self.step + 1], ease(self.prog))
            if self.step == 2 and self.prog > .9 and not self.popped: self.popped = True; self.bits.party(1150, 200)
    def draw(self, p):
        x, y = 1150 + math.sin(self.clock * .9) * 14, self.y + math.sin(self.clock * 1.6) * 7
        for i in range(3):
            got = self.step > i or (self.phase == 'act' and self.step == i and self.prog > .9)
            self.star(p, 1410, self.Y[i + 1] - 60, 34, got)
        p.setPen(QPen(INK, 4)); [p.drawLine(QPointF(x + a, y - 70), QPointF(x + a * .62, y + 20)) for a in (-72, 72)]
        if self.phase == 'act' or self.app.level() > .12:
            f = 34 + 40 * self.app.level() + (26 * math.sin(self.clock * 40) if self.phase == 'act' else 0)
            p.setPen(Qt.NoPen); p.setBrush(QColor('#FF8A2B')); p.drawEllipse(QPointF(x, y - 18 - f * .3), 15, max(8, f)); p.setBrush(QColor('#FFD23F')); p.drawEllipse(QPointF(x, y - 10), 8, max(5, f * .55))
        c = QColor(self.col); b = QPainterPath(); b.moveTo(x - 70, y - 70); b.cubicTo(x - 230, y - 220, x - 130, y - 350, x, y - 350); b.cubicTo(x + 130, y - 350, x + 230, y - 220, x + 70, y - 70); b.closeSubpath()
        p.save(); s = 1 + .04 * self.app.level(); p.translate(x, y); p.scale(s, s); p.translate(-x, -y)
        p.setPen(QPen(INK, 6)); p.setBrush(c); p.drawPath(b); p.setClipPath(b); p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 120)); p.drawEllipse(QPointF(x, y - 210), 48, 190); p.restore()
        pic(p, self.item, x, y - 215, 130)
        box(p, x - 50, y + 18, 100, 62, 12, '#C98B4E', INK, 5); self.draw_card(p)
    @staticmethod
    def star(p, x, y, r, on):
        q = QPolygonF([QPointF(x + (r if i % 2 == 0 else r * .45) * math.sin(i * math.pi / 5), y - (r if i % 2 == 0 else r * .45) * math.cos(i * math.pi / 5)) for i in range(10)])
        p.setPen(QPen(QColor('#E59A00' if on else '#fff'), 4)); p.setBrush(QColor('#FFD23F') if on else QColor(255, 255, 255, 90)); p.drawPolygon(q)


class Machine(Game):
    key = 'cvc'; title = 'Word Machine'
    def mouth_spot(self): return (self.slots[-1][0] + 215, 165) if self.app.s['mouth'] else None
    def setup(self):
        ch = list(self.label[:8]); n = len(ch); self.ang = 0.0; self.out = 0.0; self.idle = 0.0; self.held = None
        self.slots = [(800 + (i - (n - 1) / 2) * 160, 165) for i in range(n)]
        spots = [(800 + (i - (n - 1) / 2) * 190, 800 + (i % 2) * 18) for i in range(n)]
        order = list(range(n))
        while n > 1 and order == list(range(n)) and len(set(ch)) > 1: random.shuffle(order)
        self.tiles = [dict(c=c, x=spots[order[i]][0], y=spots[order[i]][1], home=spots[order[i]], slot=None, col=FOAM[(i + self.n) % 6]) for i, c in enumerate(ch)]
    def ready(self): self.set('build')
    def open(self, c): return [i for i, t in enumerate(self.label[:8]) if t == c and not any(q['slot'] == i for q in self.tiles)]
    def put(self, tile, i):
        tile['slot'] = i; tile['x'], tile['y'] = self.slots[i]; self.held = None; self.idle = 0; self.bits.add(10, *self.slots[i], ['#FFD23F', tile['col']], 180, 60, 9, 500, .6, 'o')
        if all(t['slot'] is not None for t in self.tiles): self.model()
    def tap(self, x, y):
        if self.phase != 'build': return super().tap(x, y)
        for t in reversed(self.tiles):
            if t['slot'] is None and abs(t['x'] - x) < 80 and abs(t['y'] - y) < 85: self.held = t; self.idle = 0; self.start = (x, y); return
    def drag(self, x, y):
        if self.held: self.held['x'], self.held['y'] = x, y; self.idle = 0
    def drop(self, x, y):
        t = self.held
        if not t: return
        self.held = None; free = self.open(t['c'])
        near = [i for i in free if abs(self.slots[i][0] - x) < 95 and abs(self.slots[i][1] - y) < 130]
        if near: self.put(t, near[0])
        elif abs(x - self.start[0]) + abs(y - self.start[1]) < 20 and free: self.put(t, free[0])     # a simple click works too
    def typed(self, ch):
        if self.phase == 'build':
            for t in self.tiles:
                if t['slot'] is None and t['c'].lower() == ch.lower(): self.put(t, self.open(t['c'])[0]); return
    def length(self, s): return 2.6 if s == 2 else 1.7
    def update(self, dt):
        if self.phase == 'act': self.ang += dt * 3.2
        if self.phase == 'listen': self.ang += dt * self.app.level() * 3
        for t in self.tiles:
            if t['slot'] is None and t is not self.held: t['x'] += (t['home'][0] - t['x']) * min(1, dt * 8); t['y'] += (t['home'][1] - t['y']) * min(1, dt * 8)
        if self.phase == 'build' and not self.held:
            self.idle += dt
            if self.idle > 9: t = next(t for t in self.tiles if t['slot'] is None); self.put(t, self.open(t['c'])[0])
        if self.phase == 'act' and self.step == 2:
            self.out = ease((self.prog - .25) / .65)
            if .85 < self.prog < .88 and len(self.bits.b) < 60: self.bits.party(1390, 520)
    def back(self, p):
        sky(p, '#FFF0D6', '#FFF8EC', '#E9C98F', 730)
        box(p, 330, 320, 760, 400, 40, '#6FB7D6'); box(p, 1060, 610, 480, 46, 22, '#56616C'); [dot(p, x, 633, 13, '#C9D2DA') for x in range(1100, 1530, 62)]
        p.setPen(QPen(INK, 5)); [p.drawLine(QPointF(x, 656), QPointF(x, 730)) for x in (1140, 1480)]
        box(p, 1020, 440, 84, 190, 16, '#4F93B1')
    def draw(self, p):
        gear(p, 470, 460, 92, self.ang, '#FFD23F'); gear(p, 612, 570, 78, -self.ang * 1.18 + .32, '#FF8A2B'); gear(p, 450, 634, 60, -self.ang * 1.5, '#8AD19B', 8)
        done = min(1, (self.step + (self.prog if self.phase == 'act' else 0)) / 2) if self.phase not in ('intro', 'build') else 0
        dot(p, 840, 510, 140, '#EAF6FB', INK, 7)
        if self.out < .02:
            if pixmap(self.item):
                pic(p, self.item, 840, 510, 190, alpha=.2); p.save(); p.setClipRect(QRectF(700, 615 - 210 * done, 280, 260)); pic(p, self.item, 840, 510, 190); p.restore()
            else: text(p, '?' if done < 1 else self.label, 840, 510, 110, w=220)
        for i in range(3): dot(p, 770 + i * 70, 682, 16, '#2FA85A' if self.step > i or self.phase == 'cheer' else '#F3F6F8', INK, 4)
        for x, y in self.slots: box(p, x - 70, y - 88, 140, 176, 22, '#fff', '#F5A623' if self.phase == 'model' else INK, 6)
        for i, c in enumerate(self.label[:8]): foam(p, c, *self.slots[i], 112, '#DDE3E8', alpha=.75, line=True) if self.open(c) and i in self.open(c) else None
        for t in sorted(self.tiles, key=lambda t: t is self.held):
            wob = math.sin(self.clock * 2.4 + t['home'][0]) * 5 if t['slot'] is None and t is not self.held else 0
            hop = abs(math.sin(self.t * 6 - (t['slot'] or 0) * .6)) * 12 if self.phase in ('model', 'act') and self.t < 1.2 else 0
            foam(p, t['c'], t['x'], t['y'] - hop, 112 if t is not self.held else 130, t['col'], wob, line=True)
        if self.out: pic(p, self.item, mix(1060, 1390, self.out), mix(560, 500, self.out), mix(80, 270, self.out), math.sin(self.clock * 3) * 4 * self.out) or text(p, self.label, 1390, 540, 120, w=380)


class Train(Game):
    key = 'cvcv'; title = 'Choo-Choo Train'
    X = (330, 490, 650, 2300)
    def setup(self): self.x = -700.0; self.beats = self.app.s.beats(self.item, self.label); self.cols = random.sample(FOAM, 3); self.puff = 0
    def length(self, s): return 2.4 if s == 2 else 1.6
    def update(self, dt):
        if self.phase == 'intro': self.x = mix(-700, self.X[0], ease(self.t / .8))
        elif self.phase == 'act':
            e = self.prog ** 2 if self.step == 2 else ease(self.prog); self.x = mix(self.X[self.step], self.X[self.step + 1], e); self.puff += dt
            if self.puff > .09: self.puff = 0; self.bits.add(1, self.x + 590, 480, ['#fff', '#E6ECF0'], 40, 130, 24, -60, 1.2, 'o', 4)
        elif self.phase == 'cheer' and self.t < .06: self.bits.party()
        elif self.phase not in ('cheer', 'over'): self.x = self.X[self.step]
        if self.phase == 'listen' and self.app.level() > .15 and random.random() < .3: self.bits.add(1, self.x + 590, 480, ['#fff'], 30, 110, 18, -60, .9, 'o', 4)
    def back(self, p):
        sky(p, gy=690); cloud(p, 150, 130); cloud(p, 1400, 170, 1.2)
        p.setPen(Qt.NoPen); p.setBrush(QColor('#86C56B')); [p.drawEllipse(QPointF(x, 720), 330, 150) for x in (150, 1360)]; p.fillRect(QRectF(-2000, 690, 6000, 500), QColor('#9BD17F'))
        p.setPen(QPen(QColor('#8C5A35'), 16)); [p.drawLine(QPointF(x, 738), QPointF(x - 14, 766)) for x in range(-30, 1660, 62)]; p.setPen(QPen(QColor('#56616C'), 10)); p.drawLine(QPointF(-500, 738), QPointF(2200, 738))
    def draw(self, p):
        rot = self.x / 34; on = -1
        if self.phase in ('model', 'act'): on = 0 if self.t < .42 else 1 if self.t < .95 else -1
        for i in (0, 1):
            x = self.x - 130 + i * 290; y = 560 - (16 if on == i else 0)
            p.setPen(QPen(INK, 10)); p.drawLine(QPointF(x + 250, 690), QPointF(x + 292, 690))
            box(p, x, y, 252, 138, 22, '#FFE27A' if on == i else '#fff', self.cols[i], 12); text(p, self.beats[i], x + 126, y + 50, 78, w=220)
            [self.wheel(p, x + w, 704, rot) for w in (58, 196)]
        x = self.x + 455; c = self.cols[2]
        box(p, x, 500, 120, 195, 16, c); box(p, x + 22, 525, 72, 66, 8, '#DDF3FF', INK, 4); box(p, x + 105, 575, 175, 120, 26, c); box(p, x + 118, 505, 46, 74, 6, '#56616C'); box(p, x + 106, 486, 70, 26, 8, '#56616C'); dot(p, x + 278, 635, 17, '#FFD23F', INK, 4)
        [self.wheel(p, x + w, 704, rot) for w in (50, 150, 232)]; self.draw_card(p)
    @staticmethod
    def wheel(p, x, y, a):
        dot(p, x, y, 33, '#3A4550', INK); p.setPen(QPen(QColor('#C9D2DA'), 5)); [p.drawLine(QPointF(x, y), QPointF(x + 24 * math.cos(a + k), y + 24 * math.sin(a + k))) for k in (0, 2.094, 4.189)]


class Bath(Game):
    key = 'letters'; title = 'Letter Bath'; tries = 2; ear = (800, 838)
    mouth_at = (1215, 265)
    def __init__(self, *a): self.tub = []; self.hop = {}; super().__init__(*a)
    def setup(self): self.col = FOAM[self.n % 6]; self.y = 265.0; self.splash = False; self.tx = 0
    def update(self, dt):
        if self.phase == 'act' and self.step == 1:
            q = self.prog / .6; self.tx = 330 + (len(self.tub) - (1 if self.splash else 0)) % 9 * 118
            if not self.splash and q >= 1: self.splash = True; self.tub.append((self.item, self.label, self.col)); self.bits.add(60, self.tx, 600, ['#BFE6FF', '#7CC7F5', '#fff'], 360, 420, 13, 900, 1.2, 'o', 40)
        if random.random() < dt * 2: self.bits.add(1, random.uniform(330, 1270), 590, ['#fff', '#E6F6FF'], 20, 60, 15, -30, 1.5, 'o')
    def back(self, p):
        sky(p, '#D8F1F4', '#F2FBFC', '#C9DDE2', 780); p.setPen(QPen(QColor('#C4E4E9'), 4))
        for x in range(-800, 2400, 110): p.drawLine(QPointF(x, -100), QPointF(x, 780))
        for y in range(-60, 780, 110): p.drawLine(QPointF(-800, y), QPointF(2400, y))
        p.setPen(QPen(INK, 14)); p.setBrush(Qt.NoBrush); t = QPainterPath(); t.moveTo(1400, 580); t.lineTo(1400, 430); t.cubicTo(1400, 360, 1310, 360, 1310, 430); p.drawPath(t)
        [dot(p, x, 800, 24, '#FFD23F', INK) for x in (340, 1260)]
    def draw(self, p):
        p.setPen(Qt.NoPen); p.setBrush(QColor('#7CC7F5')); p.drawRoundedRect(QRectF(226, 560, 1148, 160), 30, 30)
        for i, (k, l, c) in enumerate(self.tub):
            j = len(self.tub) - i
            if j <= 9:
                h = max(0, self.hop.get(i, 0) - self.clock); foam(p, l, 330 + i % 9 * 118, 590 + math.sin(self.clock * 1.8 + i) * 8 - 90 * math.sin(min(1, h) * math.pi), 108, c, math.sin(self.clock * 1.3 + i * 2) * 9)
        w = QPainterPath(); w.moveTo(206, 640)
        for x in range(206, 1400, 20): w.lineTo(x, 632 + math.sin(x / 46 + self.clock * 2.4) * 8)
        w.lineTo(1394, 640); w.cubicTo(1394, 760, 1300, 796, 1210, 796); w.lineTo(390, 796); w.cubicTo(300, 796, 206, 760, 206, 640)
        p.setPen(QPen(INK, 7)); p.setBrush(QColor(255, 255, 255, 235)); p.drawPath(w)
        if not self.splash and self.phase != 'over':
            x, y, r, s = 800, 265, math.sin(self.clock * 2) * 3, 330
            if self.phase == 'intro': y = mix(-250, 265, bounce(self.t / .8))
            if self.phase == 'model': s *= 1 + .08 * math.sin(min(1, self.t * 1.6) * math.pi)
            if self.phase == 'listen': s *= 1 + .22 * self.app.level()
            if self.phase == 'act' and self.step == 0: y -= abs(math.sin(self.prog * math.pi * 3)) * 90; r = math.sin(self.prog * 26) * 16
            if self.phase == 'act' and self.step == 1: q = min(1, self.prog / .6); x = mix(800, self.tx, q); y = mix(265, 600, q) - 220 * math.sin(q * math.pi); s = mix(330, 108, q); r = q * 360
            foam(p, self.label, x, y, s, self.col, r)
    def tap(self, x, y):
        if 520 < y < 700:
            for i in range(max(0, len(self.tub) - 9), len(self.tub)):
                if abs(330 + i % 9 * 118 - x) < 60:
                    self.hop[i] = self.clock + 1
                    if self.phase == 'listen': k = self.tub[i][0]; self.app.close_ears(); self.set('model'); self.app.say(k, False, self.listen)
                    return
        super().tap(x, y)
    def typed(self, ch):
        """Press a letter on the keyboard and that letter comes next."""
        if self.phase == 'listen' and self.step == 0:
            for k, l in self.app.s.active('letters'):
                if k == ch.lower() and k != self.item: self.app.close_ears(); self.queue[self.n] = (k, l); self.item, self.label = k, l; self.setup(); self.set('intro'); return


class Rocket(Game):
    key = 'numbers'; title = 'Count Rocket'; tries = 2; ear = (420, 822)
    mouth_at = (870, 244)
    def setup(self): self.k = int(self.item); self.fuel = 0; self.ry = 0.0; self.boom = False
    def spot(self, i): return 420 + (i % 5 - (min(5, self.k) - 1) / 2) * 108, 510 + i // 5 * 108
    def act_sound(self, clip):
        if self.step == 0: self.app.say_back(clip, None, lambda: self.count(1))
        else: super().act_sound(clip)
    def count(self, i):
        if i > self.k: self.audio = True; return
        self.fuel = i; self.bits.add(12, 1160, 560, ['#FFD23F', '#FFF3B8'], 220, 60, 10, 400, .6, 'o'); self.app.say(str(i), False, lambda: self.count(i + 1))
    def length(self, s): return 1.0 if s == 0 else 3.0
    def update(self, dt):
        if self.phase == 'act' and self.step == 1:
            self.ry = -1100 * max(0, self.prog - .2) ** 2 * 1.6
            if self.prog > .1: self.bits.add(3, 1160, 700 + self.ry, ['#FF8A2B', '#FFD23F', '#fff'], 130, -190, 20, 100, .7, 'o', 24)
            if self.prog > .8 and not self.boom: self.boom = True; self.bits.party(1100, 220)
    def back(self, p):
        sky(p, '#1F2A63', '#5661B4', '#8E94C9', 760); rnd = random.Random(4)
        for _ in range(90): dot(p, rnd.uniform(-300, 1900), rnd.uniform(0, 700), rnd.uniform(1.5, 4), '#fff')
        dot(p, 1430, 150, 78, '#F4E7B0'); dot(p, 1405, 130, 14, '#DFCF8E'); dot(p, 1455, 175, 20, '#DFCF8E'); box(p, 1020, 752, 280, 30, 8, '#56616C')
    def draw(self, p):
        box(p, 130, 88, 580, 312, 40, '#fff', '#F5A623' if self.phase == 'model' else INK, 7)
        foam(p, self.label, 420, 242, 250 * (1 + .1 * self.app.level() * (self.phase == 'listen')), FOAM[self.k % 6])
        for i in range(self.k):
            x, y = self.spot(i); pop = min(1, max(0, (self.t - i * .06) * 5)) if self.phase == 'intro' else 1
            if i >= self.fuel: Balloon.star(p, x, y, 46 * pop + .1, True)
            else: Balloon.star(p, x, y, 40, False)
        y = 750 + self.ry + (math.sin(self.clock * 60) * 3 if self.phase == 'act' and self.step == 1 and self.prog < .3 else 0); x = 1160
        p.setPen(QPen(INK, 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(QColor('#E23B35'))
        for s in (-1, 1): p.drawPolygon(QPolygonF([QPointF(x + s * 88, y - 150), QPointF(x + s * 150, y), QPointF(x + s * 70, y - 26)]))
        b = QPainterPath(); b.moveTo(x - 92, y - 20); b.lineTo(x - 92, y - 330); b.cubicTo(x - 92, y - 450, x - 30, y - 520, x, y - 550); b.cubicTo(x + 30, y - 520, x + 92, y - 450, x + 92, y - 330); b.lineTo(x + 92, y - 20); b.closeSubpath(); p.setBrush(QColor('#F7F9FB')); p.drawPath(b)
        p.save(); p.setClipPath(b); p.fillRect(QRectF(x - 100, y - 560, 200, 130), QColor('#E23B35')); p.restore(); p.setBrush(Qt.NoBrush); p.drawPath(b); dot(p, x, y - 365, 42, '#8FD0FF', INK, 7)
        for i in range(self.k):
            h = 270 / self.k; box(p, x - 55, y - 36 - h * (i + 1), 110, max(6, h - 6), 6, '#FFD23F' if i < self.fuel else '#DFE5EA', INK, 3)


class Paint(Game):
    key = 'colors'; title = 'Paint Splash'; ear = (330, 822)
    mouth_at = (497, 610); mouth_size = 205
    def setup(self): self.shape = self.n % 5; self.parts, self.lines = self.art(self.shape); self.done = 0; self.hit = False
    @staticmethod
    def art(k):
        def el(x, y, a, b, r=0): q = QPainterPath(); q.addEllipse(QPointF(0, 0), a, b); return QTransform().translate(x, y).rotate(r).map(q)
        def poly(*pts): q = QPainterPath(); q.addPolygon(QPolygonF([QPointF(*a) for a in pts])); q.closeSubpath(); return q
        def rr(x, y, w, h, r): q = QPainterPath(); q.addRoundedRect(QRectF(x, y, w, h), r, r); return q
        if k == 0: return [el(-120, 60, 150, 110, 18), el(120, 60, 150, 110, -18), el(-110, -130, 170, 130, 28).united(el(110, -130, 170, 130, -28))], [el(0, -20, 32, 170)]
        if k == 1: return [poly((-300, 0), (-190, -60), (-190, 60)).united(poly((-220, 0), (-330, -130), (-330, 130))), el(30, 0, 240, 150), el(20, -10, 80, 110)], [el(170, -45, 16, 16)]
        if k == 2: return [rr(-190, -40, 380, 260, 10), poly((-240, -40), (0, -240), (240, -40)), rr(-45, 70, 90, 150, 8)], [rr(-150, 20, 70, 70, 6), rr(80, 20, 70, 70, 6)]
        if k == 3:
            f = [el(125 * math.cos(a), 125 * math.sin(a) - 70, 78, 78) for a in (0, 2 * math.pi / 3, 4 * math.pi / 3)]; g = [el(125 * math.cos(a), 125 * math.sin(a) - 70, 78, 78) for a in (math.pi / 3, math.pi, 5 * math.pi / 3)]
            return [f[0].united(f[1]).united(f[2]), g[0].united(g[1]).united(g[2]), el(0, -70, 72, 72)], []
        return [rr(-280, 20, 560, 120, 40), poly((-170, 20), (-100, -110), (110, -110), (180, 20)), el(-150, 140, 62, 62).united(el(150, 140, 62, 62))], [el(-150, 140, 22, 22), el(150, 140, 22, 22)]
    def update(self, dt):
        if self.phase == 'act' and self.prog > .4 and not self.hit:
            self.hit = True; self.done = self.step + 1; c = self.parts[self.step].boundingRect().center(); self.bits.add(46, 1010 + c.x(), 430 + c.y(), [COLOR[self.item], QColor(COLOR[self.item]).lighter(120).name()], 480, 130, 17, 700, 1, 'o', 40)
            if self.step == 2: self.bits.party(1010, 380, 60)
        if self.phase != 'act': self.hit = False
    def back(self, p): sky(p, '#E9E2F5', '#F6F2FB', '#CBBBE0', 790); box(p, 620, 60, 790, 720, 30, '#F3EBDD', '#8C5A35', 16)
    def draw(self, p):
        c = QColor(COLOR[self.item]); p.save(); p.translate(1010, 430)
        for i, q in enumerate(self.parts): p.setPen(QPen(INK, 8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(c.lighter(100 + 14 * (i % 2)) if i < self.done else QColor('#D6D3CC')); p.drawPath(q)
        p.setBrush(QColor('#fff')); [p.drawPath(q) for q in self.lines]; p.restore()
        s = 1 + .07 * (math.sin(min(1, self.t * 1.6) * math.pi) if self.phase == 'model' else self.app.level() * (self.phase == 'listen'))
        p.save(); p.translate(330, 290); p.scale(s, s); q = QPainterPath()
        for i in range(145): a = i * math.tau / 144; r = 165 + 30 * math.sin(a * 7 + self.clock * .8) + 14 * math.sin(a * 3); pt = QPointF(r * math.cos(a), r * math.sin(a)); q.moveTo(pt) if i == 0 else q.lineTo(pt)
        p.setPen(QPen(INK, 8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(c); p.drawPath(q); p.setPen(Qt.NoPen); p.setBrush(QColor(255, 255, 255, 90)); p.drawEllipse(QPointF(-55, -70), 40, 24); p.restore()
        lx, lw = (82, 278) if self.app.s['mouth'] else (130, 400)
        box(p, lx, 530, lw, 140, 34, '#fff', '#F5A623' if self.phase == 'model' else INK, 7); text(p, self.label, lx + lw / 2, 598, 88, w=lw - 40)
        if self.phase == 'act' and self.prog < .4:
            u = self.prog / .4; t = self.parts[self.step].boundingRect().center(); x = mix(330, 1010 + t.x(), u); y = mix(290, 430 + t.y(), u) - 190 * math.sin(u * math.pi); dot(p, x, y, 46, c, INK, 6); [dot(p, x - 50 * j * (1 - u), y + 12 * j, 20 - 5 * j, c) for j in (1, 2)]


def draw_face(p, R, t, talking):
    """A friendly round face around the mouth: hair, eyes that blink, eyebrows, rosy cheeks."""
    SKIN, LINE, HAIR = QColor('#FFD7B5'), QPen(INK, 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin), QColor('#7A4A2A')
    if talking:                                                                                          # a soft glow while it talks
        p.setPen(Qt.NoPen); p.setBrush(QColor(245, 166, 35, 70)); p.drawEllipse(QPointF(0, 0), R * 1.13, R * 1.13)
    p.setPen(LINE); p.setBrush(SKIN)
    for sx in (-1, 1): p.drawEllipse(QPointF(sx * R * .97, R * .05), R * .17, R * .22)                  # ears
    p.drawEllipse(QPointF(0, 0), R, R)
    head = QPainterPath(); head.addEllipse(QPointF(0, 0), R, R)
    fringe = QPainterPath(); fringe.moveTo(-R * 1.2, -R * 1.3); fringe.lineTo(R * 1.2, -R * 1.3); fringe.lineTo(R * 1.2, -R * .05)
    fringe.cubicTo(R * .95, -R * .2, R * .85, -R * .42, R * .62, -R * .44)                               # soft, short hair with a side sweep
    fringe.cubicTo(R * .35, -R * .46, R * .2, -R * .3, -R * .05, -R * .38)
    fringe.cubicTo(-R * .35, -R * .48, -R * .75, -R * .4, -R * .95, -R * .1)
    fringe.lineTo(-R * 1.2, -R * .05); fringe.closeSubpath()
    p.setBrush(HAIR); p.drawPath(head.intersected(fringe))
    tuft = QPainterPath(); tuft.moveTo(-R * .05, -R * .97); tuft.cubicTo(R * .02, -R * 1.2, R * .3, -R * 1.16, R * .22, -R * .99)
    p.setBrush(Qt.NoBrush); p.setPen(QPen(HAIR, 9, Qt.SolidLine, Qt.RoundCap)); p.drawPath(tuft)
    p.setPen(Qt.NoPen); p.setBrush(QColor(255, 120, 130, 80))
    for sx in (-1, 1): p.drawEllipse(QPointF(sx * R * .58, R * .22), R * .17, R * .11)                   # cheeks
    blink = (t % 3.7) < .13
    up = R * (.05 if talking else 0)
    for sx in (-1, 1):
        ex, ey = sx * R * .36, -R * .12
        if blink:
            p.setPen(QPen(QColor('#3B2A20'), 5, Qt.SolidLine, Qt.RoundCap)); p.drawArc(QRectF(ex - R * .1, ey - R * .06, R * .2, R * .12), 200 * 16, 140 * 16)
        else:
            p.setPen(Qt.NoPen); p.setBrush(QColor('#3B2A20')); p.drawEllipse(QPointF(ex, ey), R * .095, R * .115)          # friendly dot eyes
            p.setBrush(QColor('#fff')); p.drawEllipse(QPointF(ex + R * .035, ey - R * .04), R * .035, R * .04)
        p.setPen(QPen(HAIR, 6, Qt.SolidLine, Qt.RoundCap)); q = QPainterPath()
        q.moveTo(ex - R * .13, ey - R * .22 - up); q.quadTo(ex, ey - R * .27 - up, ex + R * .13, ey - R * .22 - up); p.drawPath(q)
    p.setPen(QPen(QColor('#E0A882'), 5, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(-R * .1, R * .02, R * .2, R * .16), 200 * 16, 140 * 16)                           # nose


def draw_mouth(p, cx, cy, pose, lit=False, size=250, t=0.0):
    """A friendly face whose mouth shows the lips, teeth and tongue for each sound."""
    w, o, rnd, tt, bt, tuck, tongue = pose
    p.save(); p.translate(cx, cy)
    R = size * .48; draw_face(p, R, t, lit)
    p.translate(0, R * .5); p.scale(.62, .62)
    W = size * .72 * (.35 + .75 * w) * (1 - .3 * rnd); H = size * (.015 + .46 * o)
    lip = max(6.0, size * .055 * (1.25 if o < .02 else 1))
    m = QPainterPath(); m.moveTo(-W / 2, 0)
    m.cubicTo(-W / 2 * (1 - .45 * rnd) , -H * .75, W / 2 * (1 - .45 * rnd), -H * .75, W / 2, 0)
    m.cubicTo(W / 2 * (1 - .4 * rnd), H * 1.1, -W / 2 * (1 - .4 * rnd), H * 1.1, -W / 2, 0); m.closeSubpath()
    if H > 3 and not tuck:
        p.setPen(Qt.NoPen); p.setBrush(QColor('#6B1E2B')); p.drawPath(m)
        p.save(); p.setClipPath(m); top = -H * .6
        if o > .2: p.setBrush(QColor('#E8737E')); p.drawEllipse(QPointF(0, H * .55), W * .32, H * .35)       # tongue at rest
        if tt: p.setBrush(QColor('#fff')); p.drawRect(QRectF(-W, top - 20, 2 * W, 20 + min(H * .45, size * .065)))
        if bt: p.setBrush(QColor('#fff')); p.drawRect(QRectF(-W, H * .78 - min(H * .4, size * .05), 2 * W, 40))
        if tongue == 2: p.setBrush(QColor('#E8737E')); p.drawEllipse(QPointF(0, -H * .1), W * .2, H * .32)       # tongue up behind the teeth
        p.restore()
        if tongue == 1:                                                                                  # tongue tip between the teeth
            p.setPen(QPen(QColor('#C4505D'), 3)); p.setBrush(QColor('#E8737E')); p.drawEllipse(QPointF(0, H * .25), W * .2, max(9, H * .45))
            p.setBrush(QColor('#fff')); p.setPen(Qt.NoPen); p.drawRect(QRectF(-W * .3, -H * .45, W * .6, H * .3))
    LIP = QColor('#D9576B')
    if tuck:                                                                                             # f, v: top teeth resting on the lower lip
        tw, th_ = W * .5, size * .07
        p.setPen(QPen(QColor('#C9CFD4'), 2)); p.setBrush(QColor('#fff')); p.drawRoundedRect(QRectF(-tw / 2, -th_ * .55, tw, th_), 4, 4)
        p.setPen(QPen(QColor('#E3E7EA'), 2)); [p.drawLine(QPointF(x, -th_ * .5), QPointF(x, th_ * .4)) for x in (-tw / 6, tw / 6)]
        p.setPen(QPen(LIP, lip, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush)
        q = QPainterPath(); q.moveTo(-W / 2, 0); q.cubicTo(-W / 4, -th_ * 1.1, W / 4, -th_ * 1.1, W / 2, 0); p.drawPath(q)             # upper lip, lifted
        p.setPen(QPen(LIP, lip * 1.5, Qt.SolidLine, Qt.RoundCap))
        q = QPainterPath(); q.moveTo(-W * .42, th_ * .55); q.cubicTo(-W * .15, th_ * .2, W * .15, th_ * .2, W * .42, th_ * .55); p.drawPath(q)   # lower lip, tucked up
    elif H > 3:
        p.setPen(QPen(LIP, lip, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)); p.setBrush(Qt.NoBrush); p.drawPath(m)
    elif w < .54:                                                                                        # m, b, p: lips pressed together
        p.setPen(QPen(LIP, lip * 1.05, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush)
        for dy in (-lip * .5, lip * .5):
            q = QPainterPath(); q.moveTo(-W / 2, 0); q.cubicTo(-W / 4, dy * 1.6, W / 4, dy * 1.6, W / 2, 0); p.drawPath(q)
        p.setPen(QPen(QColor('#C4505D'), 3, Qt.SolidLine, Qt.RoundCap)); p.drawLine(QPointF(-W / 2 - 8, -3), QPointF(-W / 2 - 4, 3)); p.drawLine(QPointF(W / 2 + 8, -3), QPointF(W / 2 + 4, 3))
    else:                                                                                                # resting
        p.setPen(QPen(LIP, lip, Qt.SolidLine, Qt.RoundCap)); p.setBrush(Qt.NoBrush)
        q = QPainterPath(); q.moveTo(-W / 2, 0); q.cubicTo(-W / 4, 5, W / 4, 5, W / 2, 0); p.drawPath(q)
    p.restore()


ALL = [Bath, Rocket, Paint, Balloon, Car, Machine, Train]
NOTE = {'letters': 'letters', 'numbers': 'numbers', 'colors': 'colors', 'vc': 'VC words', 'cv': 'CV words', 'cvc': 'CVC words', 'cvcv': 'CVCV words'}
