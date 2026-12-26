"""Mouth shapes for the talking mouth beside the word card.
A word becomes a list of shapes (from its sounds); the shapes are spread over the voiced part of the clip
that is playing, so they line up with any recording, the slow one and a grown-up's own included."""
import array, json, math, os, wave

# width, open, round, top teeth, bottom teeth, lower lip under top teeth, tongue (0 none, 1 tip out, 2 up)
SHAPES = {
    'rest': (.55, .03, 0, 0, 0, 0, 0), 'mbp': (.52, 0, 0, 0, 0, 0, 0), 'fv': (.56, .14, 0, 1, 0, 1, 0),
    'th': (.56, .2, 0, 1, 0, 0, 1), 'l': (.56, .36, 0, 1, 0, 0, 2), 'oo': (.26, .22, 1, 0, 0, 0, 0),
    'oh': (.36, .55, .8, 0, 0, 0, 0), 'ah': (.62, .85, 0, 1, 0, 0, 0), 'ee': (.82, .2, 0, 1, 1, 0, 0),
    'eh': (.66, .45, 0, 1, 0, 0, 0), 'ss': (.62, .09, 0, 1, 1, 0, 0), 'sh': (.42, .2, .6, 1, 1, 0, 0),
    'kk': (.56, .44, 0, 1, 0, 0, 0), 'r': (.4, .26, .6, 1, 0, 0, 0)}
LONG = {'oo': 2.0, 'oh': 2.0, 'ah': 2.0, 'ee': 2.0, 'eh': 1.7}      # vowels last longer than consonants
SHORT = {'kk': .7, 'ss': .9}

IPA = [('tʃ', 'sh'), ('dʒ', 'sh'), ('aɪ', 'ah ee'), ('aʊ', 'ah oo'), ('ɔɪ', 'oh ee'), ('eɪ', 'eh ee'), ('oʊ', 'oh oo'), ('əʊ', 'oh oo'),
       ('ɑː', 'ah'), ('ɑ', 'ah'), ('a', 'ah'), ('æ', 'ah'), ('ʌ', 'ah'), ('ɔː', 'oh'), ('ɔ', 'oh'), ('o', 'oh'), ('ɒ', 'oh'),
       ('uː', 'oo'), ('u', 'oo'), ('ʊ', 'oo'), ('w', 'oo'), ('iː', 'ee'), ('i', 'ee'), ('ɪ', 'ee'), ('j', 'ee'),
       ('ɛ', 'eh'), ('e', 'eh'), ('ə', 'eh'), ('ɜː', 'r'), ('ɜ', 'r'), ('ɚ', 'r'), ('ɐ', 'ah'), ('ᵻ', 'ee'),
       ('m', 'mbp'), ('b', 'mbp'), ('p', 'mbp'), ('f', 'fv'), ('v', 'fv'), ('θ', 'th'), ('ð', 'th'), ('l', 'l'),
       ('s', 'ss'), ('z', 'ss'), ('t', 'ss'), ('d', 'ss'), ('n', 'ss'), ('ɾ', 'ss'), ('ʃ', 'sh'), ('ʒ', 'sh'),
       ('k', 'kk'), ('ɡ', 'kk'), ('g', 'kk'), ('ŋ', 'kk'), ('h', 'kk'), ('x', 'kk'), ('ɹ', 'r'), ('r', 'r')]


def from_ipa(ipa):
    s, out = ipa.replace('ˈ', '').replace('ˌ', '').replace('ː', 'ː'), []
    i = 0
    while i < len(s):
        for a, b in IPA:
            if s.startswith(a, i): out += b.split(); i += len(a); break
        else: i += 1                    # spaces, stress marks, sounds with no shape of their own
    merged = []
    for x in out:
        if not merged or merged[-1] != x: merged.append(x)
    return merged or ['ah']


SPELL = [('tch', 'sh'), ('ch', 'sh'), ('sh', 'sh'), ('th', 'th'), ('ph', 'fv'), ('wh', 'oo'), ('ck', 'kk'), ('ng', 'kk'), ('qu', 'kk oo'),
         ('oo', 'oo'), ('ew', 'oo'), ('ee', 'ee'), ('ea', 'ee'), ('ie', 'ee'), ('ey', 'ee'), ('ai', 'eh ee'), ('ay', 'eh ee'),
         ('oa', 'oh oo'), ('ow', 'oh oo'), ('ou', 'ah oo'), ('oy', 'oh ee'), ('oi', 'oh ee'), ('ar', 'ah r'), ('er', 'r'), ('ir', 'r'), ('ur', 'r'), ('or', 'oh r'),
         ('a', 'ah'), ('e', 'eh'), ('i', 'ee'), ('o', 'oh'), ('u', 'ah'), ('y', 'ee'), ('w', 'oo'), ('m', 'mbp'), ('b', 'mbp'), ('p', 'mbp'),
         ('f', 'fv'), ('v', 'fv'), ('l', 'l'), ('r', 'r'), ('s', 'ss'), ('z', 'ss'), ('t', 'ss'), ('d', 'ss'), ('n', 'ss'), ('c', 'kk'),
         ('k', 'kk'), ('g', 'kk'), ('q', 'kk'), ('x', 'kk ss'), ('j', 'sh'), ('h', 'kk')]


def from_spelling(text):
    """A rough guess for words a grown-up added, from their letters."""
    s, out, i = ''.join(c for c in text.lower() if c.isalpha() or c == ' '), [], 0
    if len(s) > 2 and s.endswith('e') and s[-2] not in 'aeiou': s = s[:-1]     # the quiet e in "cake"
    while i < len(s):
        for a, b in SPELL:
            if s.startswith(a, i): out += b.split(); i += len(a); break
        else: i += 1
    return [x for n, x in enumerate(out) if n == 0 or out[n - 1] != x] or ['ah']


_known, _sound = None, {}


def shapes_for(key, text, assets):
    global _known
    if _known is None:
        try:
            with open(os.path.join(assets, 'mouth.json')) as f: _known = json.load(f)
        except (OSError, ValueError): _known = {}
    return _known.get(key) or from_spelling(text)


def sound_of(path):
    """(seconds, voiced start, voiced end, loudness every 10 ms 0-1) of a clip; worked out once per file."""
    try: st = os.stat(path); tag = (path, st.st_mtime, st.st_size)
    except OSError: return None
    if tag in _sound: return _sound[tag]
    try:
        with wave.open(path) as w:
            rate, ch, width, raw = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.readframes(w.getnframes())
    except (OSError, EOFError, wave.Error): return None
    if width != 2: return None
    a = array.array('h', raw)
    if ch > 1: a = a[::ch]
    n = max(1, rate // 100); env = []
    for i in range(0, len(a) - n + 1, n):
        seg = a[i:i + n]; env.append(math.sqrt(sum(x * x for x in seg) / n))
    top = max(env) if env else 0
    if not top: return None
    env = [min(1.0, x / top) for x in env]
    on = [i for i, x in enumerate(env) if x > .12] or [0, len(env) - 1]
    r = _sound[tag] = (len(a) / rate, on[0] / 100, (on[-1] + 1) / 100, env)
    return r


def pose(shapes, snd, t):
    """The mouth at t seconds into the clip: a blend of shapes, opened by how loud the voice is right then."""
    rest = SHAPES['rest']
    if not snd or t < 0: return rest
    secs, a, b, env = snd
    if t < a - .06 or t > b + .1: return rest
    w = [LONG.get(s, SHORT.get(s, 1.0)) for s in shapes]; tot = sum(w)
    u = min(max((t - a) / max(b - a, .05), 0), .9999) * tot
    i = 0
    while i < len(w) - 1 and u > w[i]: u -= w[i]; i += 1
    f = u / w[i]
    cur, nxt = SHAPES[shapes[i]], SHAPES[shapes[i + 1]] if i + 1 < len(shapes) else rest
    k = max(0, (f - .6) / .4); k = k * k * (3 - 2 * k)                        # glide into the next sound near the end
    p = [x + (y - x) * k for x, y in zip(cur, nxt)]
    if t < a: p = [x + (r - x) * (a - t) / .06 for x, r in zip(p, rest)]       # opening at the start
    if t > b: p = [x + (r - x) * min(1, (t - b) / .1) for x, r in zip(p, rest)]
    loud = env[min(len(env) - 1, int(t * 100))] if env else 1
    p[1] *= .55 + .45 * min(1, loud * 1.6)
    return p
