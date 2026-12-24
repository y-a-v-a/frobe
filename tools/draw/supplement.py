"""Characters Froben's case does not have, assembled from the sorts it does have. Nothing here is drawn from imagination:
every contour is a piece of an averaged impression, moved, cut, turned or (small K and Z only) scaled. All are marked 'supplement'.
"""
import json, numpy as np, cv2, ufoLib2
from fontTools.misc.transform import Transform
from fontTools.pens.transformPen import TransformPen
from draw import outline, to_glyph
from average import AOS, ALEAD
import register as R
from cut import CUT, DRAFT, EVIDENCE
U = 1000 / 84


class Sort:
    """An averaged impression addressed in font units."""
    def __init__(s, name):
        s.m = json.load(open('research/metrics.json'))['sorts'][name]; s.img = np.load(f'work/avg/{name}.npz')['med']
    def u(s, x): return ((x - s.m['left']) / U + ALEAD) * AOS
    def v(s, y): return (R.UP - (y + s.m['base']) / U) * AOS


def make_j():
    """Head and dot of the i, stem and tail of the long second letter in the ij sort."""
    i, d = Sort('i'), Sort('ij'); H, W = d.img.shape; cut, soft = 120., 60.
    stem = lambda s, y, x0, x1: np.array([x for x in np.arange(x0, x1, .5) if s.img[int(round(s.v(y))), int(round(s.u(x)))] > .5])
    a = stem(i, cut, 0, 214); b = stem(d, cut, 200, 420); shift = a.mean() - b.mean()                       # ij second stem -> i stem
    M = np.float32([[1, 0, i.u(0) - d.u(-shift) + 0.], [0, 1, i.v(0) - d.v(0)]]); t = d.img.copy(); t[:, :int(d.u(b.min() - 40))] = 0
    t = cv2.warpAffine(t, M, (i.img.shape[1], i.img.shape[0])); y = (R.UP - np.arange(i.img.shape[0]) / AOS) * U - i.m['base']; w = np.clip((y - cut) / soft + .5, 0, 1)[:, None]
    return outline(None, i.m['left'], -i.m['base'], img=(i.img * w + t * (1 - w)).astype(np.float32)), round(i.m['width'])


def make_v():
    """The y with its tail cut at the baseline; the cut is rounded the way the foot of the V is."""
    s = Sort('y'); m = s.img.copy(); m[int(s.v(-6)):] = 0; m = cv2.GaussianBlur(m, (0, 0), 7) * .5 + m * .5; top = int(s.v(70)); m[:top] = s.img[:top]
    return outline(None, s.m['left'], -s.m['base'], img=m.astype(np.float32)), round(s.m['width'])


def make_small(name, ratio):
    """A capital brought down to the height of the heading fount; the loss of stroke weight is given back as an even outline offset."""
    s = Sort(name); h, w = s.img.shape; M = np.float32([[ratio, 0, s.u(0) * (1 - ratio)], [0, ratio, s.v(0) * (1 - ratio)]]); m = cv2.warpAffine(s.img, M, (w, h), flags=cv2.INTER_AREA)
    stem = 62.                                                                                                # stem width of the text capitals
    cs, _ = outline(None, s.m['left'], -s.m['base'], img=m, thin=-(1 - ratio) * stem / 2, n=20, k=ratio)
    return (cs, _), round(s.m['width'] * ratio + (1 - ratio) * stem)


def main():
    f = ufoLib2.Font.open(DRAFT); ev = json.load(open(EVIDENCE)); new = {}
    def glyph(name, uni, note, width):
        if name in f: del f[name]
        g = f.newGlyph(name); g.width = round(width); g.unicodes = [uni] if uni else []; ev[name] = dict(status='supplement', note=note); new[name] = g; return g
    def parts(name, uni, note, comps, width=None):
        x = 0; g = glyph(name, uni, note, 0); g.width = round(sum(f[c[0]].width for c in comps) if width is None else width)
        for c in comps:
            base, t = c[0], (c[1] if len(c) > 1 else None); g.getPen().addComponent(base, (*t[:4], round(t[4]), round(t[5])) if t else (1, 0, 0, 1, round(x), 0)); x += f[base].width
        return g
    (cs, w), adv = make_j(); to_glyph(glyph('j', 0x6A, 'head of the i, tail of the ij sort', adv), cs)
    (cs, w), adv = make_v(); to_glyph(glyph('v', 0x76, 'the y without its tail', adv), cs)
    parts('w', 0x77, 'two v side by side, the printers\' way of making a w', [('v',), ('v',)]); parts('W', 0x57, 'two V side by side', [('V',), ('V',)])
    parts('J', 0x4A, 'the I: one capital served for both letters', [('I',)]); parts('U', 0x55, 'the V: one capital served for both letters', [('V',)])
    r = json.load(open('research/metrics.json'))['sorts']; capH = f['H'].getBounds(f).yMax; scH = f['h.sc'].getBounds(f).yMax; k = scH / capH
    for c in 'KZ': (cs, w), adv = make_small(c, k); to_glyph(glyph(c.lower() + '.sc', None, f'the text capital, scaled to {k:.2f} with its weight restored', adv), cs)
    parts('j.sc', None, 'the small I', [('i.sc',)]); parts('u.sc', None, 'the small V', [('v.sc',)]); parts('w.sc', None, 'two small V side by side', [('v.sc',), ('v.sc',)])
    xh = f['x'].getBounds(f).yMax; p = f['period'].getBounds(f); c = f['comma'].getBounds(f); pw, cw = f['period'].width, f['comma'].width; asc = f['l'].getBounds(f).yMax
    parts('colon.alt', None, 'two periods, 247 units apart, as in the clean colons on scans 300 and 335', [('period',), ('period', (1, 0, 0, 1, 5, 247))], pw)
    if CUT == 'Punch': parts('colon', 0x3A, 'two periods, as in the clean colons; the ragged upper dot of the common one is a flaw in the casting', [('period',), ('period', (1, 0, 0, 1, 5, 247))], pw)
    f['semicolon'].unicodes = [0x3B, 0x37E]                                   # which is what it is: the Greek question mark
    up = asc - c.yMax; parts('quoteright', 0x2019, 'a raised comma', [('comma', (1, 0, 0, 1, 0, up))], cw)
    parts('quoteleft', 0x2018, 'a raised comma, turned', [('comma', (-1, 0, 0, -1, cw, asc + c.yMin))], cw)
    d = cw * .8; parts('quotedblright', 0x201D, 'two raised commas', [('comma', (1, 0, 0, 1, 0, up)), ('comma', (1, 0, 0, 1, d, up))], cw + d)
    parts('quotedblleft', 0x201C, 'two raised commas, turned', [('comma', (-1, 0, 0, -1, cw, asc + c.yMin)), ('comma', (-1, 0, 0, -1, cw + d, asc + c.yMin))], cw + d)
    f['quoteright'].unicodes = [0x2019, 0x27]; f['quotedblright'].unicodes = [0x201D, 0x22]
    s = f['slash'].getBounds(f); parts('exclam', 0x21, 'the steep hyphen over a period, after the "punctus admirativus" of the time', [('period',), ('slash', (1, 0, 0, 1, (pw - f['slash'].width) / 2 + 24, asc - s.yMax))], pw + 20)
    f['hyphen'].unicodes = [0x2D, 0x2010, 0xAD]; parts('endash', 0x2013, 'the long sloped hyphen', [('hyphen.long',)]); parts('emdash', 0x2014, 'two long sloped hyphens', [('hyphen.long',), ('hyphen.long',)])
    for name, uni, src, note in (('tildecomb', 0x303, 'mtilde', 'the stroke of the m-tilde sort'), ('urcomb', 0x1DD1, 'tur', 'the hook of the -tur sort'), ('zigzagcomb', 0x35B, 'tur', 'the hook of the -tur sort')):
        top = max(f[src].contours, key=lambda q: min(p.y for p in q.points)); g = glyph(name, uni, note, 0); xs = [p.x for p in top.points if p.type]; dx = -round((min(xs) + max(xs)) / 2) - 180
        q = top.copy() if hasattr(top, 'copy') else __import__('copy').deepcopy(top); [setattr(p, 'x', p.x + dx) for p in q.points]; g.contours.append(q)
    g = glyph('.notdef', None, 'empty box', 460); pen = g.getPen()
    for a, b, c_, d_ in ((40, 0, 420, 700), (80, 40, 380, 660)):
        q = [(a, b), (c_, b), (c_, d_), (a, d_)]; q = q if a == 40 else q[::-1]; pen.moveTo(q[0]); [pen.lineTo(z) for z in q[1:]]; pen.closePath()
    f.save(DRAFT, overwrite=True); json.dump(ev, open(EVIDENCE, 'w'), indent=1); print(len(new), 'supplement glyphs', sorted(new))


if __name__ == '__main__': main()
