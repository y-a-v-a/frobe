"""Accented letters, foreign letters and signs, put together from sorts of the book. The rules of supplement.py hold here too: every piece is a
measured one, moved, turned or cut. A few are scaled, with their weight restored (small K and Z were first): superior a and o, TM, the R in its ring, braces.
Runs after supplement.py. Writes glyphs into the draft and the glyph lists into sources/features.fea.
"""
import json, re, unicodedata, numpy as np, cv2, ufoLib2
import punch
from fontTools.pens.statisticsPen import StatisticsPen
from draw import outline, to_glyph
from average import AOS, ALEAD
from supplement import Sort, U
from cut import CUT, DRAFT, EVIDENCE, draft
from accents import AT
import register as R

ACUTE, GRAVE, CIRC, TILDE, MACRON, BREVE, DOT, DIER, RING, DACUTE, CARON, TURNED, COMMA, CEDILLA, OGONEK = 0x301, 0x300, 0x302, 0x303, 0x304, 0x306, 0x307, 0x308, 0x30A, 0x30B, 0x30C, 0x312, 0x326, 0x327, 0x328
NAME = {ACUTE: 'acute', GRAVE: 'grave', CIRC: 'circumflex', TILDE: 'tilde', MACRON: 'macron', BREVE: 'breve', DOT: 'dotaccent', DIER: 'dieresis', RING: 'ring', DACUTE: 'hungarumlaut', CARON: 'caron', TURNED: 'commaturnedabove', COMMA: 'commaaccent', CEDILLA: 'cedilla', OGONEK: 'ogonek'}
COMB = {m: n + 'comb' for m, n in NAME.items()}
LETTERS = [chr(c) for c in (*range(0xC0, 0x180), *range(0x218, 0x21C), 0x1E80, 0x1E81, 0x1E82, 0x1E83, 0x1E84, 0x1E85, 0x1EBC, 0x1EBD, 0x1EF2, 0x1EF3, *(c + d for c in (0x1E02, 0x1E0A, 0x1E1E, 0x1E40, 0x1E56, 0x1E60, 0x1E6A) for d in (0, 1)))]
SIBLING = {'a': 'a', 'e': 'e', 'i': 'i', 'o': 'o', 'u': 'u', 'y': 'u', 'w': 'w'}
LEAN = 12.4                                                                 # what the stems of the u lose on either side before it is enlarged to a U: then they are as wide as those of H and I
CAPITAL_GAP = 42                                                            # above capitals nothing can be measured: Greek capitals carry their accents in front. As close as over eta, the closest


class Case:
    def __init__(s): s.f = ufoLib2.Font.open(DRAFT); s.ev = json.load(open(EVIDENCE)); s.place = json.load(open('research/accents.json')); s.new = []
    def box(s, n): return s.f[n].getBounds(s.f)
    def glyph(s, name, uni, note, width):
        if name in s.f: del s.f[name]
        g = s.f.newGlyph(name); g.width = round(width); g.unicodes = [uni] if isinstance(uni, int) else list(uni or []); s.ev[name] = dict(status='supplement', note=note); s.new.append(name); return g
    def put(s, name, uni, note, width, comps, contours=None):
        """comps: names, (name, x, y) or (name, (a, b, c, d, e, f))"""
        g = s.glyph(name, uni, note, width); pen = g.getPen()
        for c in comps:
            c = (c,) if isinstance(c, str) else c; t = c[1] if len(c) == 2 else (1, 0, 0, 1, *(c[1:] or (0, 0))); pen.addComponent(c[0], (*(float(round(v, 3)) if v % 1 else int(v) for v in t[:4]), round(t[4]), round(t[5])))
        if contours: to_glyph(g, contours)
        return g
    def middle(s, n): p = StatisticsPen(s.f); s.f[n].draw(p); return p.meanX, p.meanY, .5 * np.arctan2(2 * p.covariance, p.varianceX - p.varianceY)
    def turn(s, n, by, x, y):
        """The sort turned by so many degrees, its middle on (x, y)."""
        mx, my, _ = s.middle(n); a = np.radians(by); c, d = np.cos(a), np.sin(a); return n, (c, d, -d, c, x - (c * mx - d * my), y - (d * mx + c * my))
    def stroke(s, n, angle, x, y): return s.turn(n, angle - np.degrees(s.middle(n)[2]), x, y)          # a hyphen, laid at this angle
    def mark(s, m, x, y, up=True):
        """A mark with its middle on x and its foot (or its top, for marks below) on y."""
        b = s.box(m); return m, round(x - (b.xMin + b.xMax) / 2), round(y - (b.yMin if up else b.yMax))


# ---- pieces: averaged impressions, cut and joined as images, then outlined like any other average ----
def image(name):
    """Average of a sort in glyph units: (image, matrix from glyph units to its pixels)."""
    if name.startswith('gr:'): ev = json.load(open(EVIDENCE))[name[3:]]; img, l, b = np.load(f"work/avg/{ev['sort']}.npz")['med'], ev['shift'][0], -ev['shift'][1]
    else: q = Sort(name); img, l, b = q.img, q.m['left'], q.m['base']
    k = AOS / U; return img, np.array([[k, 0, (ALEAD - l / U) * AOS - .5], [0, -k, (R.UP - b / U) * AOS - .5], [0, 0, 1]])


def join(pieces, width, thin=0., n=360, blur=5., k_=1., whole=None):
    """pieces: (sort, (a, b, c, d, e, f) in units or (dx, dy), cut) where cut(x, y) > 0 keeps ink, in the units of the sort. Cut edges are softened like printed ones."""
    H, W = int((R.UP + R.DOWN) * AOS), int((width / U + 2 * ALEAD) * AOS); k = AOS / U; C = np.array([[k, 0, ALEAD * AOS - .5], [0, -k, R.UP * AOS - .5], [0, 0, 1]]); out = np.zeros((H, W), np.float32); soft = np.zeros((H, W), np.float32)
    v, u = np.mgrid[:H, :W]; X, Y = (u - C[0, 2]) / k, (C[1, 2] - v) / k
    for name, t, *cut in pieces:
        t = (1, 0, 0, 1, *t) if len(t) == 2 else t; T = np.array([[t[0], t[2], t[4]], [t[1], t[3], t[5]], [0, 0, 1]], float); img, M = image(name); A = C @ T @ np.linalg.inv(M); p = cv2.warpAffine(img, A[:2], (W, H), flags=cv2.INTER_CUBIC)
        if cut:
            I = np.linalg.inv(T); x, y = I[0, 0] * X + I[0, 1] * Y + I[0, 2], I[1, 0] * X + I[1, 1] * Y + I[1, 2]; m = np.clip(cut[0](x, y) / 8 + .5, 0, 1).astype(np.float32); edge = cv2.GaussianBlur(((m > .02) & (m < .98)).astype(np.float32), (0, 0), 9); soft = np.maximum(soft, np.clip(edge * 4, 0, 1)); p = p * m
        out = np.maximum(out, p)
    g = cv2.GaussianBlur(out, (0, 0), blur); return outline(whole, 0, 0, img=(out * (1 - soft) + g * soft).astype(np.float32), thin=thin, n=n, k=k_)[0]


def scaled(name, k, x=0, y=0, stem=62.):
    """A sort scaled by k, the lost weight given back."""
    return outline(None, 0, 0, img=canvas(name, k, x, y), thin=-(1 - k) * stem / 2, n=40, k=k)[0]


def canvas(name, k, x, y):
    img, M = image(name); q = AOS / U; w = int((900 / U + 2 * ALEAD) * AOS); C = np.array([[q, 0, ALEAD * AOS - .5], [0, -q, R.UP * AOS - .5], [0, 0, 1]]); return cv2.warpAffine(img, (C @ np.array([[k, 0, x], [0, k, y], [0, 0, 1]]) @ np.linalg.inv(M))[:2], (w, img.shape[0]), flags=cv2.INTER_AREA)


def marks(c):
    """Marks above stand for a letter of x-height, marks below under the baseline; all centred on AT, without width."""
    xh = c.box('x').yMax; f = c.f; a, g = c.box('acutecomb.i'), c.box('gravecomb.i'); aw, gw, foot = a.xMax - a.xMin, g.xMax - g.xMin, xh + c.place['acutecomb.i']['gap']
    at = lambda n, x, y: (n, round(x - c.box(n).xMin), round(y - c.box(n).yMin))
    c.put('circumflexcomb', CIRC, 'the acute and the grave of iota, leaning together: a circumflex is a rise and a fall', 0, [at('acutecomb.i', AT - aw + 14, foot - 20), at('gravecomb.i', AT - 14, foot - 20 + (a.yMax - a.yMin) - (g.yMax - g.yMin))])
    c.put('caroncomb', CARON, 'the grave and the acute of iota, meeting at the foot', 0, [at('gravecomb.i', AT - gw + 16, foot - 20), at('acutecomb.i', AT - 16, foot - 20)])
    c.put('hungarumlautcomb', DACUTE, 'the acute of iota, twice', 0, [at('acutecomb.i', AT - aw - 6 + 20, foot), at('acutecomb.i', AT + 6 + 20, foot)])
    d, p, r, l = c.box('dasiacomb'), c.box('psilicomb'), c.box('dasiacomb.w'), c.box('psilicomb.o'); w = 226; c.put('ringcomb', RING, 'the rough breathing of omega and the smooth one of omicron, closed to a ring', 0, [at('dasiacomb.w', AT - w / 2, xh + 36), at('psilicomb.o', AT + w / 2 - (l.xMax - l.xMin), xh + 36 + (r.yMax - r.yMin - l.yMax + l.yMin) / 2)])
    b = c.box('perispomenicomb'); cut = b.xMin + .40 * (b.xMax - b.xMin); cs = join([('gr:perispomenicomb', (400, 0), lambda x, y: np.minimum(x - cut, y - b.yMin + 20))], 500); q = [z[0] for k in cs for z in k]; dx = AT - (min(z[0] for z in q) + max(z[0] for z in q)) / 2; to_glyph(c.glyph('brevecomb', BREVE, 'the second half of the circumflex over alpha', 0), [[(*((z[0] + dx, z[1]) for z in n[:3]), *n[3:]) for n in k] for k in cs])
    c.put('macroncomb', MACRON, 'the short hyphen, laid level', 0, [c.stroke('hyphen', 0, AT, xh + 118)])
    dot = max(f['dieresiscomb'].contours, key=lambda k: min(z.x for z in k.points)); g_ = c.glyph('dotaccentcomb', DOT, 'one of the two dots of the diaeresis', 0); k = __import__('copy').deepcopy(dot); xs = [z.x for z in k.points if z.type]      # round; the dot of the i slants, and over a z it reads as an acute
    [setattr(z, 'x', z.x + round(AT - (min(xs) + max(xs)) / 2)) for z in k.points]; g_.contours.append(k)
    m = c.box('comma'); c.put('commaaccentcomb', COMMA, 'a comma under the letter', 0, [('comma', round(AT - (m.xMin + m.xMax) / 2), round(-48 - m.yMax))]); c.put('commaturnedabovecomb', TURNED, 'a comma, turned', 0, [('comma', (-1, 0, 0, -1, round(AT + (m.xMin + m.xMax) / 2), round(xh + 40 + m.yMax)))])
    c.put('cedillacomb', CEDILLA, 'the smooth breathing, hung under the letter', 0, [('psilicomb', 0, round(12 - p.yMax))]); c.put('ogonekcomb', OGONEK, 'the rough breathing, hung under the letter', 0, [('dasiacomb', 0, round(22 - d.yMax))])
    for n, m, u in (('acute', 'acutecomb', 0xB4), ('grave', 'gravecomb', 0x60), ('dieresis', 'dieresiscomb', 0xA8), ('macron', 'macroncomb', 0xAF), ('cedilla', 'cedillacomb', 0xB8), ('circumflex', 'circumflexcomb', 0x2C6), ('caron', 'caroncomb', 0x2C7), ('breve', 'brevecomb', 0x2D8), ('dotaccent', 'dotaccentcomb', 0x2D9), ('ring', 'ringcomb', 0x2DA), ('ogonek', 'ogonekcomb', 0x2DB), ('tilde', 'tildecomb', 0x2DC), ('hungarumlaut', 'hungarumlautcomb', 0x2DD)):
        b = c.box(m); c.put(n, u, 'the mark by itself', b.xMax - b.xMin + 60, [(m, round(30 - b.xMin), 0)])


def accented(c):
    """Letter + mark for every character of LETTERS that Unicode takes apart into the two, and the same over the heading capitals."""
    made = {}; P = c.place
    def one(name, uni, base, m, small=False, alt=''):
        low = base.islower() and not small; l = base.lower(); sib = SIBLING.get(l); mk = COMB[m]; b0 = {'i': 'dotlessi', 'j': 'dotlessj'}.get(base, base) if low and m < COMMA else base
        if small: b0 = l + '.sc'
        b0 += alt
        if m in (ACUTE, GRAVE) and sib: mk = f'{mk}.{sib}'
        b = c.box(b0); w = c.f[b0].width; mid = b.xMax - {'J.alt': 91, 'j.sc.alt': 67}.get(b0, (b.xMax - b.xMin) / 2); note = f'{b0} and {mk}'
        if m == CARON and base in 'dtlL' and not small:                       # Czech and Slovak printers use a comma beside tall letters
            q = c.box('quoteright'); x = {'d': b.xMax + 14, 't': b.xMax - 26, 'l': b.xMax + 10, 'L': b.xMin + 300}[base]; y = {'t': -40}.get(base, 0); c.put(name, uni, f'{b0} and a raised comma', w + {'d': 100, 't': 60, 'l': 120, 'L': 0}[base], [b0, ('quoteright', round(x - q.xMin), y)]); return
        if m == CEDILLA and l in 'gklnr': m, mk = (TURNED, COMB[TURNED]) if base == 'g' and not small else (COMMA, COMB[COMMA]); note = f'{b0} and a comma'   # Latvian: Unicode calls it a cedilla, readers a comma
        if m in (COMMA, CEDILLA, OGONEK):
            q = c.box(mk); foot = lambda x0, x1: min(y for k in c.f[b0].contours for y in [z.y for z in k.points if x0 <= z.x <= x1] or [0]); x = mid + {'t': 20, 'T': 0, 'r': -45, 'R': 0}.get(base, 0); y = 0
            if m == OGONEK: x = b.xMax - {'a': 80, 'e': 130, 'i': 80, 'u': 60, 'A': 110, 'E': 110, 'I': 100, 'U': 90 if alt else 370}.get(base if not small else l.upper(), 80) + (q.xMax - q.xMin) / 2 - 40
            c.put(name, uni, note, w, [b0, (mk, round(x - AT), y)]); return
        info = P.get(mk, P['dieresiscomb'] if m == DIER else None); off = info['off'] if info and m in (ACUTE, GRAVE) else 0; q = c.box(mk); xh = c.box('x').yMax; rise = q.yMin - xh                                  # his distance above the letter
        if m == TILDE: off, rise = -10, 125
        y = b.yMax + (rise if low and b.yMax < 520 else min(rise, CAPITAL_GAP + (22 if m in (TILDE, MACRON) else 0))); x = mid + (off if low else off * .6); x += {'L': -120, 'l.sc': -80, 'd': 60, 'h': -90, 'b': -100}.get(b0, 0)
        c.put(name, uni, note, w, [b0, (mk, round(x - (q.xMin + q.xMax) / 2), round(y - q.yMin))])
    for ch in LETTERS:
        d = unicodedata.normalize('NFD', ch)
        if len(d) != 2 or ord(d[1]) not in NAME: continue
        base, m = d[0], ord(d[1]); name = base + NAME[m] if not (base in 'gGkKlLnNrR' and m == CEDILLA) else base + 'commaaccent'
        if ch in 'ãẽĩõũñ': made[ch] = (name, base, m); continue                # cast in 1516
        one(name, ord(ch), base, m); made[ch] = (name, base, m)
    for ch, (name, base, m) in list(made.items()):
        if ch.islower(): one(name + '.sc', None, base, m, small=True)
        if base in 'jJuU': one(name + ('.sc.alt' if ch.islower() else '.alt'), None, base, m, small=ch.islower(), alt='.alt')
    return made


def graft(upper, x0, x1, width, cut=120.):
    """A letter whose last stem (between x0 and x1) runs on into the tail of the ij sort."""
    d = Sort('ij'); H = int(round((R.UP - (cut + d.m['base']) / U) * AOS)); u = lambda q, x: int(((x - q.m['left']) / U + ALEAD) * AOS); s = Sort(upper); h = int(round((R.UP - (cut + s.m['base']) / U) * AOS))
    a = [x for x in np.arange(x0, x1, .5) if s.img[h, u(s, x)] > .5]; b = [x for x in np.arange(200, 420, .5) if d.img[H, u(d, x)] > .5]; dx = np.mean(a) - np.mean(b)
    return join([(upper, (0, 0), lambda x, y: np.maximum(y - cut + 20, x0 - x)), ('ij', (dx, 0), lambda x, y: np.minimum(cut + 20 - y, x - min(b) + 60))], width, blur=3.)


def letters(c):
    """Letters of other languages that are more than a letter and a mark."""
    f, put, box, st = c.f, c.put, c.box, c.stroke; w = lambda n: f[n].width; j = f['j']; sz = lambda n: (box(n).xMax - box(n).xMin, box(n).yMax - box(n).yMin)
    top = max(j.contours, key=lambda k: min(z.y for z in k.points)); g = c.glyph('dotlessj', 0x237, 'the j without its dot', j.width); [g.contours.append(__import__('copy').deepcopy(k)) for k in j.contours if k is not top]
    X = lambda n: (box(n).xMin + box(n).xMax) / 2; Y = lambda n: (box(n).yMin + box(n).yMax) / 2
    for a, small in (('o', 0), ('O', 0), ('o.sc', 1)):
        n = {'o': 'oslash', 'O': 'Oslash', 'o.sc': 'oslash.sc'}[a]; u = {'o': 0xF8, 'O': 0xD8}.get(a); q = 50 if a == 'O' else 58; r = np.radians(q)
        put(n, u, f'{a} and a steep hyphen' if a == 'o' else f'{a} and two long hyphens, end to end', w(a), [a, st('slash', q, X(a), Y(a))] if a == 'o' else [a, *(st('hyphen.long', q, X(a) + e * np.cos(r), Y(a) + e * np.sin(r)) for e in ((-200, 200) if a == 'O' else (-110, 110)))])
    for n, u, a, x, y, h in (('lslash', 0x142, 'l', X('l'), 370, 'hyphen'), ('Lslash', 0x141, 'L', box('L').xMin + 130, 390, 'hyphen.mid'), ('lslash.sc', None, 'l.sc', box('l.sc').xMin + 105, 270, 'hyphen')): put(n, u, f'{a} and a hyphen', w(a), [a, (h, round(x - c.middle(h)[0]), round(y - c.middle(h)[1]))])
    for n, u, a, x, y, h in (('Dcroat', 0x110, 'D', 150, 360, 'hyphen.mid'), ('Eth', 0xD0, 'D', 150, 360, 'hyphen.mid'), ('dcroat.sc', None, 'd.sc', 120, 255, 'hyphen'), ('hbar', 0x127, 'h', 110, 560, 'hyphen'), ('Tbar', 0x166, 'T', X('T'), 330, 'hyphen.mid'), ('tbar', 0x167, 't', X('t'), 215, 'hyphen')): put(n, u, f'{a} and a hyphen, laid level', w(a), [a, st(h, 0, x, y)])
    put('Hbar', 0x126, 'H and two hyphens, laid level', w('H'), ['H', st('hyphen.long', 0, X('H') - 170, 540), st('hyphen.long', 0, X('H') + 170, 540)])
    put('AE', 0xC6, 'A and E on one body', w('A') + w('E') - 175, ['A', ('E', w('A') - 175, 0)]); put('OE', 0x152, 'O and E on one body', w('O') + w('E') - 190, ['O', ('E', w('O') - 190, 0)])
    put('ae.sc', None, 'a.sc and e.sc on one body', w('a.sc') + w('e.sc') - 130, ['a.sc', ('e.sc', w('a.sc') - 130, 0)]); put('oe.sc', None, 'o.sc and e.sc on one body', w('o.sc') + w('e.sc') - 130, ['o.sc', ('e.sc', w('o.sc') - 130, 0)])
    put('germandbls', 0xDF, 'long s and a raised 3: long s with a z of the time, as the letter began', w('longs') + w('three') - 20, ['longs', ('three', w('longs') - 20, 150)]); put('uni1E9E', 0x1E9E, 'two S, as W is two V', 2 * w('S') - 60, ['S', ('S', w('S') - 60, 0)]); put('germandbls.sc', None, 'two s.sc', 2 * w('s.sc'), ['s.sc', ('s.sc', w('s.sc'), 0)])
    put('IJ', 0x132, 'I and J', w('I') + w('J'), ['I', ('J', w('I'), 0)]); put('kgreenlandic', 0x138, 'the small capital K', w('k.sc'), ['k.sc']); put('napostrophe', 0x149, 'a raised comma and n', w('quoteright') + w('n'), ['quoteright', ('n', w('quoteright'), 0)])
    to_glyph(c.glyph('eng', 0x14B, 'n with the tail of the ij sort', w('n')), graft('n', 300, 420, w('n'))); to_glyph(c.glyph('Eng', 0x14A, 'N with the tail of the ij sort', w('N')), graft('N', 560, 700, w('N')))
    s = Sort('b'); to_glyph(c.glyph('thorn', 0xFE, 'the p with the ascender of the b', w('p')), join([('p', (0, 0)), ('b', (box('p').xMin - box('b').xMin + 0, 0), lambda x, y: np.minimum(y - 330, 150 - x))], w('p'), whole='thorn'))
    stem = 175; to_glyph(c.glyph('Thorn', 0xDE, 'the I with the bowl of the P, lowered', w('P') - 10), join([('I', (0, 0)), ('P', (20, -165), lambda x, y: np.minimum(x - stem + 40, y - 290))], w('P')))
    put('eth', 0xF0, 'o, a steep hyphen turned to the left, a short one across', w('o'), ['o', st('slash', 122, X('o') + 5, 470), st('hyphen', 20, X('o') + 10, 545)])
    put('periodcentered', [0xB7, 0x2219], 'a raised period', w('period'), [('period', 0, 150)]); p = w('period'); put('ldot', 0x140, 'l and a raised period', w('l') + p - 30, ['l', ('period', w('l') - 20, 240)]); put('Ldot', 0x13F, 'L and a raised period', w('L'), ['L', ('period', 270, 260)])


# ---- J and U as letters of their own. Froben has neither; his grandson's shop has both in 1569 (PROGRESS.md, 19). Only behind ss07 and salt ----
STEP = lambda z: (lambda q: q * q * (3 - 2 * q))(np.clip(z, 0, 1))


def hooked(tip, k, mid=230., wide=160.):
    """The I with the left half of its head, its stem fading around `mid` into the long s, turned upside down and scaled by k, its hook reaching down to `tip`.
    That is what the J of 1569 looks like: a serif on the left, and a foot that swings to the left and ends in a drop."""
    I, s = Sort('I'), Sort('longs'); H, W = int((R.UP + R.DOWN) * AOS), int((460 / U + 2 * ALEAD) * AOS); q = AOS / U; C = np.array([[q, 0, ALEAD * AOS - .5], [0, -q, R.UP * AOS - .5], [0, 0, 1]]); v, u = np.mgrid[:H, :W]; X, Y = (u - C[0, 2]) / q, (C[1, 2] - v) / q
    def stem(o, y, x0, x1): r = o.img[int(round(o.v(y)))]; a = [x for x in np.arange(x0, x1, .5) if r[int(o.u(x))] > .5]; return (a[0] + a[-1]) / 2, a[-1]
    top = 698.; y0 = tip + k * top; ci, right = stem(I, mid, 60, 300); cs, _ = stem(s, (y0 - mid) / k, 0, 200); T = np.array([[-k, 0, ci + k * cs], [0, -k, y0], [0, 0, 1]]); out = np.zeros((H, W), np.float32)
    knob = lambda x, y: STEP((x - 57 - .05 * (y - 300)) / 8 + .5)             # the long s has a small spur on its left, at the height of the bar of the f; it goes
    for name, M_, keep in (('I', np.eye(3), lambda: STEP((Y - mid) / wide + .5) * STEP((right + 8 - X) / 10 + .5)), ('longs', T, lambda: (1 - STEP((Y - mid) / wide + .5)) * knob((ci + k * cs - X) / k, (y0 - Y) / k))):
        img, M = image(name); out += cv2.warpAffine(img, (C @ M_ @ np.linalg.inv(M))[:2], (W, H), flags=cv2.INTER_CUBIC) * keep().astype(np.float32)
    w = (STEP((Y - 580) / 40) * STEP((X - ci) / 30)).astype(np.float32); return cv2.GaussianBlur(out, (0, 0), 7) * w + out * (1 - w)               # the cut end of the head, rounded like a printed one


def own(c):
    """J.alt and U.alt, their small capitals, IJ.alt. The letters with accents are made with the others, in accented()."""
    f = c.f; w = lambda n: f[n].width; k = 1.55; low = -3
    big = outline('u', Sort('u').m['left'], -Sort('u').m['base'], lean=LEAN)[0]; foot = min(z[0][1] for n in big for z in n); at = lambda p: (p[0] * k - 26, (p[1] - foot) * k + low)
    to_glyph(c.glyph('U.alt', None, f'the u, {k} times as large, thinned to the weight of a capital (Basel, 1569)', 625), [[(*map(at, z[:3]), *z[3:]) for z in n] for n in big])
    img = hooked(-230, 1.08); to_glyph(c.glyph('J.alt', None, 'the I with half its head, the long s upside down for a tail (Basel, 1569)', 285), outline('J.alt', 0, 0, img=img)[0])
    k = c.box('h.sc').yMax / c.box('H').yMax; g = (1 - k) * 31; k -= g / c.box('H').yMax; x, y = ALEAD * AOS - .5, R.UP * AOS - .5; m = cv2.warpAffine(img, np.float32([[k, 0, x * (1 - k)], [0, k, y * (1 - k)]]), img.shape[::-1], flags=cv2.INTER_AREA)
    more = 2 * (1 - k) * punch.INK if CUT == 'Punch' else 0                  # the small I beside it lost less in Punch than the other letters did
    to_glyph(c.glyph('j.sc.alt', None, f'the J of its own, scaled to {k:.2f} with its weight restored', 285 * k + 2 * g + 8), outline(None, 8, 0, img=m, thin=-(g + more), n=40, k=k)[0]); c.put('u.sc.alt', None, 'the u: it already has the height and the weight', w('u'), ['u'])
    c.put('IJ.alt', None, 'I and the J of its own', w('I') + w('J.alt'), ['I', ('J.alt', w('I'), 0)])


def signs(c):
    f, put, box, st = c.f, c.put, c.box, c.stroke; w = lambda n: f[n].width; X = lambda n: (box(n).xMin + box(n).xMax) / 2; Y = lambda n: (box(n).yMin + box(n).yMax) / 2; L, M, S, V, v = 'hyphen.long', 'hyphen.mid', 'hyphen', 'slash', 'slash.short'; ax = 195      # ax: height of the middle of figures and x
    two = lambda n, *t: [n, *t]
    # arithmetic: hyphens laid level, upright or aslant
    put('minus', 0x2212, 'the long hyphen, laid level', 520, [st(L, 0, 260, ax)]); put('plus', 0x2B, 'two long hyphens, level and upright', 520, [st(L, 0, 260, ax), st(L, 90, 260, ax)]); put('equal', 0x3D, 'two long hyphens, laid level', 520, [st(L, 0, 260, ax + 75), st(L, 0, 260, ax - 75)]); put('notequal', 0x2260, 'the equal sign and a steep hyphen', 520, ['equal', st(V, 65, 260, ax)])
    put('plusminus', 0xB1, 'plus and minus', 520, [('plus', 0, 60), st(L, 0, 260, -95)]); put('multiply', 0xD7, 'two hyphens crossed', 440, [st(M, 45, 220, ax), st(M, 135, 220, ax)]); put('divide', 0xF7, 'the long hyphen between two dots of the diaeresis', 520, [st(L, 0, 260, ax), c.mark('dotaccentcomb', 260, ax + 70), c.mark('dotaccentcomb', 260, ax - 70, up=False)])
    q = 200 * np.cos(np.radians(24)); put('less', 0x3C, 'two hyphens meeting', 480, [st(M, 24, 240, ax + 78), st(M, -24, 240, ax - 78)]); b = c.f['less'].width; put('greater', 0x3E, 'the less sign, turned', 480, [('less', (-1, 0, 0, -1, 480, 2 * ax))]); put('lessequal', 0x2264, 'less and a level hyphen', 480, [('less', 0, 70), st(M, 0, 240, -75)]); put('greaterequal', 0x2265, 'greater and a level hyphen', 480, [('greater', 0, 70), st(M, 0, 240, -75)])
    t = box('tildecomb'); put('asciitilde', 0x7E, 'the stroke of the m-tilde sort', 520, [('tildecomb', round(260 - (t.xMin + t.xMax) / 2), round(ax - (t.yMin + t.yMax) / 2))]); put('approxequal', 0x2248, 'two tildes', 520, [('asciitilde', 0, 75), ('asciitilde', 0, -75)]); put('logicalnot', 0xAC, 'a long hyphen laid level, a short one upright', 520, [st(L, 0, 260, ax + 70), st(S, 90, 450, ax - 30)])
    put('asciicircum', 0x5E, 'two steep hyphens leaning together', 460, [st(v, 58, 148, 540), st(v, 122, 312, 540)]); put('underscore', 0x5F, 'the long hyphen, laid level', 470, [st(L, 0, 235, -140)]); put('bar', 0x7C, 'two steep hyphens, upright', 240, [st(V, 90, 120, 0), st(V, 90, 120, 420)]); put('brokenbar', 0xA6, 'two short steep hyphens, upright', 240, [st(v, 90, 120, -20), st(v, 90, 120, 440)]); put('backslash', 0x5C, 'the steep hyphen, leaning back', w(V), [st(V, 107, w(V) / 2, Y(V))])
    # brackets
    g = 150; put('bracketleft', 0x5B, 'hyphens, upright and level', 270, [st(V, 90, 100, 60), st(V, 90, 100, 455), st(S, 0, 165, 660), st(S, 0, 165, -145)]); put('bracketright', 0x5D, 'the left bracket, turned', 270, [('bracketleft', (-1, 0, 0, -1, 270, 515))])
    k = .5; h = join([('parenleft', (k, 0, 0, k, 130 - k * 83, 430 - k * 259), lambda x, y: y - 259), ('parenright', (k, 0, 0, k, 130 - k * 200, 430 - k * 178), lambda x, y: 178 - y), ('parenright', (k, 0, 0, k, 130 - k * 200, 88 - k * 178), lambda x, y: y - 178), ('parenleft', (k, 0, 0, k, 130 - k * 83, 88 - k * 259), lambda x, y: 259 - y)], 300, thin=-.5 * 55 / 2, k_=k)
    to_glyph(c.glyph('braceleft', 0x7B, 'halves of the parentheses, scaled to .5 with their weight restored', 270), h); put('braceright', 0x7D, 'the left brace, turned', 270, [('braceleft', (-1, 0, 0, -1, 270, 515))])
    # figures and units
    z = w('zero'); put('percent', 0x25, 'two zeros and a steep hyphen', 2 * z + 110, [('zero', 0, 300), st('slash', 60, z + 55, 300), ('zero', z + 110, 0)]); put('perthousand', 0x2030, 'three zeros and a steep hyphen', 3 * z + 110, ['percent', ('zero', 2 * z + 110, 0)]); put('numbersign', 0x23, 'two steep hyphens crossed by two long ones', 560, [st(V, 76, 200, 230), st(V, 76, 360, 230), st(L, 0, 280, 310), st(L, 0, 280, 150)])
    up = 340
    for n, u, a in (('onesuperior', 0xB9, 'one'), ('twosuperior', 0xB2, 'two')): put(n, u, f'the {a} of the page numbers, raised', w(a), [(a, 0, up)])
    put('threesuperior', 0xB3, 'the three of the page numbers, raised', w('three'), [('three', 0, up + 140)]); put('fraction', 0x2044, 'the steep hyphen', 160, [st(V, 60, 80, 270)]); fr = lambda n, u, a, b, dy=0: put(n, u, f'{a}, a steep hyphen and {b}', w(a) + w(b) + 190, [a, st(V, 60, w(a) + 100, 300), (b, w(a) + 190, dy)]); fr('onehalf', 0xBD, 'onesuperior', 'two'); fr('onequarter', 0xBC, 'onesuperior', 'four', 150); fr('threequarters', 0xBE, 'threesuperior', 'four', 150)
    # money, on the capitals of the heading fount: closest in size to the figures
    put('dollar', 0x24, 's.sc and a steep hyphen, twice', w('s.sc') + 30, [('s.sc', 15, 0), st(V, 84, X('s.sc') + 15, 60), st(V, 84, X('s.sc') + 40, 440)]); put('cent', 0xA2, 'c and two short hyphens, set steep', w('c') + 30, [('c', 15, 0), st(S, 78, X('c') + 40, 435), st(S, 78, X('c') - 5, -15)]); put('Euro', 0x20AC, 'c.sc and two hyphens, laid level', w('c.sc') + 40, [('c.sc', 40, 0), st(S, 0, 150, 305), st(S, 0, 145, 190)]); to_glyph(c.glyph('sterling', 0xA3, 'the f, shortened, on the foot of l.sc', w('l.sc') + 20), join([('f', (90, -190), lambda x, y: y - 330), ('f', (90, 0), lambda x, y: np.minimum(150 - y, y - 60)), ('L.sc', (15, 0), lambda x, y: 118 - y)], w('l.sc') + 60)); put('yen', 0xA5, 'y.sc and two hyphens, laid level', w('y.sc'), ['y.sc', st(S, 0, X('y.sc'), 225), st(S, 0, X('y.sc'), 105)])
    put('currency', 0xA4, 'o and four accents', 560, [('o', round(280 - X('o')), 0), *(c.turn('acutecomb.i', a - 65, 280 + 235 * np.cos(np.radians(a)), 208 + 235 * np.sin(np.radians(a))) for a in (45, 135, 225, 315))]); to_glyph(c.glyph('florin', 0x192, 'f with the tail of the ij sort', w('f') + 30), graft('f', 30, 170, w('f') + 60))
    # points and reference marks
    put('exclamdown', 0xA1, 'the exclamation mark, turned', w('exclam'), [('exclam', (-1, 0, 0, -1, w('exclam'), 420))]); put('questiondown', 0xBF, 'the question mark, turned', w('question'), [('question', (-1, 0, 0, -1, w('question'), 420))]); p = w('period'); put('ellipsis', 0x2026, 'three periods', 3 * p, ['period', ('period', p, 0), ('period', 2 * p, 0)]); m = w('comma'); put('quotesinglbase', 0x201A, 'the comma', m, ['comma']); put('quotedblbase', 0x201E, 'two commas', round(m * 1.8), ['comma', ('comma', round(m * .8), 0)])
    a, g = box('acutecomb.i'), box('gravecomb.i'); put('guilsinglleft', 0x2039, 'acute and grave of iota, meeting at the side', 200, [('acutecomb.i', round(40 - a.xMin), round(ax - 14 - a.yMin)), ('gravecomb.i', round(40 - g.xMin), round(ax + 14 - g.yMax))]); put('guilsinglright', 0x203A, 'the same, turned', 200, [('guilsinglleft', (-1, 0, 0, -1, 200, 2 * ax))]); put('guillemotleft', 0xAB, 'two single ones', 330, ['guilsinglleft', ('guilsinglleft', 130, 0)]); put('guillemotright', 0xBB, 'two single ones', 330, ['guilsinglright', ('guilsinglright', 130, 0)])
    put('dagger', 0x2020, 'two steep hyphens, upright, and a level one', 400, [st(V, 90, 200, 30), st(V, 90, 200, 400), st(M, 0, 200, 420)]); put('daggerdbl', 0x2021, 'a dagger with two arms', 400, ['dagger', st(M, 0, 200, 70)]); put('section', 0xA7, 'two s, one above the other: signum sectionis', w('s') + 50, [('s', 20, 225), ('s', 20, -65)]); put('asterisk', 0x2A, 'the acute of iota, six times', 420, [c.turn('acutecomb.i', k * 60 + 25, 210 + 95 * np.cos(np.radians(k * 60 + 90)), 540 + 95 * np.sin(np.radians(k * 60 + 90))) for k in range(6)])
    k = max(f['zero'].contours, key=lambda q: max(z.x for z in q.points) - min(z.x for z in q.points)); g = c.glyph('bullet', 0x2022, 'the zero, its inside filled', w('zero')); g.contours.append(__import__('copy').deepcopy(k)); [setattr(z_, 'y', z_.y + 40) for z_ in g.contours[0].points]
    b = box('ringcomb'); put('degree', 0xB0, 'the ring', round(b.xMax - b.xMin) + 50, [('ringcomb', round(25 - b.xMin), 20)])
    # ring and letter
    to_glyph(c.glyph('at', 0x40, 'an O, opened, around an a', w('O')), join([('O', (0, -110), lambda x, y: -np.minimum(np.minimum(x - 420, 250 - y), 596 - x)), ('a', (206, 45))], w('O'), whole='at')); put('copyright', 0xA9, 'c inside an O', w('O'), ['O', ('c', round(X('O') - X('c')), round(Y('O') - Y('c')))])
    k = .62; r = box('r.sc'); put('registered', 0xAE, 'the small capital R, scaled, inside an O', w('O'), ['O'], scaled('R.sc', k, X('O') - k * X('r.sc'), Y('O') - k * Y('r.sc'), 55))
    for n, u, a in (('ordfeminine', 0xAA, 'a'), ('ordmasculine', 0xBA, 'o')): to_glyph(c.glyph(n, u, f'the {a}, scaled to .68 with its weight restored, raised', w(a) * .68 + 15), scaled(a, .68, 5, 420))
    k = .52; t = scaled('T.sc', k, 0, 440, 55); m = scaled('M.sc', k, w('t.sc') * k + 8, 440, 55); to_glyph(c.glyph('trademark', 0x2122, 'T and M of the heading fount, scaled, raised', (w('t.sc') + w('m.sc')) * k + 20), t + m)
    k = max(f['q'].contours, key=lambda q: max(z.y for z in q.points) - min(z.y for z in q.points)); q = __import__('copy').deepcopy(k); [setattr(z_, 'y', z_.y + 268) for z_ in q.points]; g = put('paragraph', 0xB6, 'the q, raised, its bowl filled, with two steep hyphens upright', 590, [st(V, 90, 500, 235), st(V, 90, 500, 470), st(S, 0, 440, 660)]); g.contours.append(q)
    f['hyphen'].unicodes = [0x2D, 0x2010, 0x2011, 0xAD]; f['emdash'].unicodes = [0x2014, 0x2015]


BEGIN, END = '# --- written by tools/draw/compose.py: begin', '# --- written by tools/draw/compose.py: end'
OTHER = dict(ae='AE', oe='OE', oslash='Oslash', lslash='Lslash', dcroat='Dcroat Eth', germandbls='uni1E9E')


def features(c, made):
    """The lists of accented letters for sources/features.fea, between two marked lines."""
    low, cap = ([n for ch, (n, _, _) in made.items() if ch.islower() == q] for q in (True, False)); sc = lambda n: n[0].lower() + n[1:] + '.sc'; wrap = lambda v: '\n        '.join(' '.join(v[i:i + 14]) for i in range(0, len(v), 14)); alone = 'germandbls eth thorn oslash lslash hbar tbar eng kgreenlandic napostrophe ldot dotlessj'.split(), 'AE OE Eth Thorn Oslash Lslash Dcroat Hbar Tbar Eng Ldot IJ uni1E9E'.split()
    pairs = [(n, sc(n)) for n in low + list(OTHER)], [(n, sc(n)) for n in cap if sc(n) in c.f] + [(u, l + '.sc') for l, v in OTHER.items() for u in v.split()]; done = {'atilde', 'etilde', 'itilde', 'otilde', 'utilde', 'ntilde'}; T = [BEGIN, f'@low.more = [{wrap(low + alone[0])}];', f'@cap.more = [{wrap(cap + alone[1])}];', f"@above = [{' '.join(COMB[m] for m in sorted(COMB) if m < COMMA)}];", 'lookup marks_join {', *(f'    sub {b} {COMB[m]} by {n};' for ch, (n, b, m) in made.items() if n not in done), '} marks_join;', "lookup marks_undot { sub i' @above by dotlessi;  sub j' @above by dotlessj; } marks_undot;"]
    for name, v in zip(('small_more', 'small_more_caps'), pairs): T += [f'lookup {name} {{', f'    sub [{wrap([a for a, _ in v])}]', f'     by [{wrap([b for _, b in v])}];', f'}} {name};']
    f = 'sources/features.fea'; t = open(f).read(); assert BEGIN in t and END in t; open(f, 'w').write(t[:t.index(BEGIN)] + '\n'.join(T) + '\n' + t[t.index(END):])


def same_widths(f):
    """A few glyphs take their width from their own outline (loose accents, scaled small capitals). In the Punch they keep that of OG, centered, so a text runs the same in both cuts."""
    og = ufoLib2.Font.open(draft('OG')); moved = {}
    for g in f:
        d = og[g.name].width - g.width
        if d: moved[g.name] = round(d / 2); g.width = og[g.name].width
    for n, d in moved.items():
        if f[n].components and any(k.baseGlyph in moved for k in f[n].components): continue       # it moves with its base
        f[n].move((d, 0))


def main():
    c = Case(); marks(c); letters(c); own(c); made = accented(c); signs(c)
    if CUT == 'Punch': same_widths(c.f)
    c.f.save(DRAFT, overwrite=True); features(c, made); json.dump(c.ev, open(EVIDENCE, 'w'), indent=1); print(len(c.new), 'composed glyphs'); return c, made


if __name__ == '__main__': main()
