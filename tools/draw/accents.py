"""The accents of Froben's Greek, drawn for the Latin. Greek vowels with an accent were punches of their own, so every letter has its own accent;
each Latin vowel gets that of its Greek sibling (a from alpha, e from epsilon, i from iota, o from omicron, u and y from upsilon, w from omega,
all others from eta), and its place over the letter as well. Input: the averages of greek.py. Called by draw.py.
"""
import json, numpy as np, cv2
from average import AOS, ALEAD
import register as R
from cut import CUT
U = 1000 / 84
GREEK = {'a': 'alpha', 'e': 'epsilon', 'i': 'iota', 'o': 'omicron', 'u': 'upsilon', 'h': 'eta', 'w': 'omega'}
MARK = {'acute': ('acutecomb', 0x301, 'acute'), 'grave': ('gravecomb', 0x300, 'grave')}
ONE = {'dasiacomb': ('h_rough', 0x314, 'the rough breathing over eta'), 'psilicomb': ('h_smooth', 0x313, 'the smooth breathing over eta'), 'dasiacomb.w': ('w_rough', None, 'the rough breathing over omega'), 'psilicomb.o': ('o_smooth', None, 'the smooth breathing over omicron'), 'perispomenicomb': ('a_circ', 0x342, 'the circumflex over alpha')}
AT = -200                                                                   # marks have no width: they stand over the letter before


def parts(img):
    """Splits an averaged letter with its accent; bounding boxes in units, x from the edge of the window, y from the Greek baseline."""
    n, lab, st, _ = cv2.connectedComponentsWithStats((img > .5).astype(np.uint8)); big = sorted(sorted(range(1, n), key=lambda i: -st[i][4])[:2], key=lambda i: st[i][1]); u = U / AOS; out = []
    for i in big: x, y, w, h, _ = st[i]; out.append((cv2.dilate((lab == i).astype(np.uint8), np.ones((9, 9))), [(x / AOS - ALEAD) * U, R.UP * U - (y + h) * u, ((x + w) / AOS - ALEAD) * U, R.UP * U - y * u]))
    return out                                                              # accent, letter


def sorts():
    out = {}
    for m, (name, uni, what) in MARK.items():
        for g, greek in GREEK.items(): out[name if g == 'h' else f'{name}.{g}'] = (f'{g}_{m}', uni if g == 'h' else None, f'the {what} over {greek}')
    out.update(ONE); return out


def draw(font, ev, outline, to_glyph):
    seen = json.load(open('research/greek.json')); top = font['x'].getBounds(font).yMax; place = {}; new = 0
    def add(name, uni, sort, note, cs, w, width=0, shift=(0, 0), **more):
        nonlocal new
        g = font.newGlyph(name); g.width = width; g.unicodes = [uni] if uni else []; to_glyph(g, cs); z = np.load(f'work/avg/{sort}.npz'); new += 1
        ev[name] = dict(sort=sort, note=note, status='attested', greek=True, seen=int(seen.get(sort, z['total'])), averaged=int(z['n']), left=0, right=0, base_sd=0., gain=0., fit=round(w, 2), nodes=sum(map(len, cs)), shift=[round(float(s), 1) for s in shift], **more)
    for name, (sort, uni, note) in sorts().items():
        z = np.load(f'work/avg/{sort}.npz'); img = z['med']; (mask, a), (_, l) = parts(img); dx, dy = AT - (l[0] + l[2]) / 2, top - l[3]       # the Greek letter centred on AT, its top at the height of the x
        cs, w = outline(None, dx, dy, img=img * mask, n=int(z['n'])); add(name, uni, sort, note, cs, w, shift=(dx, dy)); place[name] = dict(gap=round(float(a[1] - l[3]), 1), off=round(float(a[0] + a[2] - l[0] - l[2]) / 2, 1), w=round(a[2] - a[0]), h=round(a[3] - a[1]), letter=[round(l[2] - l[0]), round(l[3])])
    z = np.load('work/avg/dots.npz'); m = z['med']; cs, w = outline(None, 0, 0, img=m, n=int(z['n'])); b = np.array([p[0] for c in cs for p in c]); dx, dy = AT - (b[:, 0].min() + b[:, 0].max()) / 2, top - DOTS; add('dieresiscomb', 0x308, 'dots', 'the two dots over iota and upsilon, counted on every third page', *outline(None, dx, dy, img=m, n=int(z['n'])), shift=(dx, dy)); place['dieresiscomb'] = dict(gap=round(float(b[:, 1].min() - DOTS), 1), off=0, w=round(float(np.ptp(b[:, 0]))), h=round(float(np.ptp(b[:, 1]))))
    z = np.load('work/avg/mu.npz'); cs, w = outline(None, 0, 0, img=z['med'], n=int(z['n'])); b = np.array([p[0] for c in cs for p in c]); print('mu', b.min(0), b.max(0)); dx = MU[0] - b[:, 0].min(); add('mu', 0xB5, 'mu', 'the mu of the Greek type, counted on every third page', *outline(None, dx, 0, img=z['med'], n=int(z['n'])), width=round(MU[0] + np.ptp(b[:, 0]) + MU[1]), shift=(dx, 0)); font['mu'].unicodes = [0xB5, 0x3BC]
    if CUT == 'OG': json.dump(place, open('research/accents.json', 'w'), indent=0)     # both cuts put them in the same places
    print(new, 'sorts from the Greek'); return place


DOTS, MU = 307, (30, 30)                                                     # height of the Greek vowels; half the usual distance between the mu and its neighbors, on either side
