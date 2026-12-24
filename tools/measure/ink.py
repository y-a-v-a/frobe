"""What ink, paper and wear did to the letters: the measurements behind punch.py -> research/ink.json.

corners  1,500 prints of a letter, sorted from light to heavy inking, averaged in eight groups. How far does the outline stay away from the point where the
         two edges beside a corner would cross? Outer and inner corners apart
again    sharpen the average for several amounts of rounding, let the edges run on until they cross, round it by the same amount again and lay it over the
         average. What is left at the corners: + sticks out, - falls short
strokes  how thick a stroke is in light, middling and heavy prints
weights  the lightest and the heaviest eighth of one letter, as outlines
figure   one sharpened letter, printed again with ever more rounding
"""
import json, os, pickle, sys, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from scipy.spatial import cKDTree
from skimage.measure import find_contours
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../draw'))
import register as R
from average import grab, AOS, ALEAD
from outline import contours, resample, smooth, tangents, area
import punch
N, U = 1500, 1000 / 84; k = U / AOS; INKED = 100                              # units per pixel of an average; grab() gives ink at about 200
CORNERS = 'n r i l p E H I T'.split(); AGAIN = 'n i r u h p a e s E H T A R'.split(); SIGMA = [5, 7, 9, 11, 12, 13, 14, 16]
STROKES = {'e': [('back', -40, 200, 130, 200), ('bar', 110, 190, 120, 275)], 'H': [('stem', -30, 480, 170, 480), ('bar', 330, 270, 330, 440)], 'n': [('stem', 0, 200, 170, 200), ('shoulder', 290, 300, 290, 480)],
           'T': [('stem', 220, 300, 440, 300), ('bar', 480, 630, 480, 760)], 'a': [('stem', 250, 240, 430, 250)]}     # a cut across the stroke, from and to


def stacks(sorts):
    """The prints themselves, all inkings, laid on each other as in average.py."""
    I = pickle.load(open('work/reg.pkl', 'rb')); rng = np.random.default_rng(1); by = defaultdict(list); pages = defaultdict(list); S = defaultdict(list); os.makedirs('work/ink', exist_ok=True)
    for j, i in enumerate(I):
        if i['sort'] in sorts and i.get('q', 0) > .9: by[i['sort']].append(j)
    for s, v in by.items():
        for j in (rng.choice(v, N, replace=False) if len(v) > N else v): pages[I[j]['page']].append((int(j), I[j]))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(grab, [(p, v, 'si') for p, v in sorted(pages.items())]):
            for j, P in r: S[I[j]['sort']].append(P)
    for s, v in S.items(): np.save(f'work/ink/{s}.npy', np.stack(v))
    return {s: len(v) for s, v in by.items()}


def edge(a):
    """Outline of an average, longest first, with its directions."""
    c = max(contours(a, AOS, R.UP, ALEAD, U, min_area=350), key=lambda c: abs(area(c))); c = c if area(c) > 0 else c[::-1]; P = smooth(resample(c, 1.), 2.5); return P, tangents(P, 3.)


def find(P, T, win=22, least=50):
    """Where the outline turns at least `least` degrees within +-win units: (index, turn)."""
    n = len(P); a = np.unwrap(np.arctan2(T[:, 1], T[:, 0])); full = np.sign(a[-1] - a[0]) * 2 * np.pi; at = lambda i: a[i % n] + (i // n) * full; i = np.arange(n); turn = np.degrees(at(i + win) - at(i - win))
    return [(j, turn[j]) for j in i if abs(turn[j]) >= least and abs(turn[j]) == np.abs(turn[(j + np.arange(-win, win + 1)) % n]).max()]


def retreat(P, j, near=20, far=38):
    """Distance between the outline and the crossing of the edges on either side, each read from 20 to 38 units away from the corner."""
    n = len(P); e = []
    for s in (-1, 1): Q = P[(j + s * np.arange(near, far)) % n]; m = Q.mean(0); e.append((m, np.linalg.svd(Q - m)[2][0]))
    M = np.stack([e[0][1], -e[1][1]], 1)
    if abs(np.linalg.det(M)) < .3: return None
    X = e[0][0] + e[0][1] * np.linalg.solve(M, e[1][0] - e[0][0])[0]; return float(np.hypot(*(P[(j + np.arange(-far, far)) % n] - X).T).min())


def corners(s, groups=8):
    S = np.load(f'work/ink/{s}.npy', mmap_mode='r'); amount = np.array([(p > INKED).sum() for p in S], float); mid = np.median(S[:400], 0) / 200; m = (mid > .5).astype(np.uint8); round_ = sum(cv2.arcLength(c, True) for c in cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]) * .95
    gain = (amount - m.sum()) / round_ * k; q = np.quantile(gain, np.linspace(.01, .99, groups + 1)); P0, T0 = edge(mid); C = find(P0, T0); out = []        # gain: ink on every side of the outline, in units, against the average
    for a, b in zip(q, q[1:]):
        w = np.where((gain >= a) & (gain < b))[0]; P, _ = edge(np.median(S[np.sort(w)], 0) / 200); t = cKDTree(P); v = [(turn, retreat(P, t.query(P0[j])[1])) for j, turn in C]
        out.append(dict(gain=round(float(gain[w].mean()), 1), outer=[round(x, 1) if x is not None else None for g, x in v if g > 0], inner=[round(x, 1) if x is not None else None for g, x in v if g < 0]))
    return s, dict(prints=len(S), sd=round(float(gain.std()), 1), groups=out)


def average(s):
    cs = sorted(contours(np.load(f'work/avg/{s}.npz')['med'], AOS, R.UP, ALEAD, U, min_area=350), key=lambda c: -abs(area(c))); return [c[::-1] for c in cs] if sum(map(area, cs)) < 0 else cs


def again(a):
    s, sig = a; cs = average(s); X, _ = punch.unprint(cs, sig); info = []; F = [punch.flat(punch.draw(x, info=info)) for x in X]; A = [resample(f, 3.) for f in F]; P = np.vstack([resample(smooth(resample(c, 2.), 1.2), 3.) for c in cs])
    off = (punch.field(P, np.vstack(A), np.vstack([np.roll(x, -1, 0) for x in A]), sig)[0] - .5) * sig * (2 * np.pi) ** .5; res = ([], [])
    for c, turn in info:
        d = np.hypot(*(P - np.array(c)).T)
        if (d < 16).sum() > 2 and abs(turn) > 45: res[turn < 0].append(float(off[d.argmin()]))
    return sig, res


def strokes(s):
    S = np.load(f'work/ink/{s}.npy', mmap_mode='r'); amount = np.array([(p > INKED).sum() for p in S]); o = np.argsort(amount); groups = [np.sort(o[int(len(o) * a):int(len(o) * b)]) for a, b in ((.02, .12), (.2, .35), (.42, .58), (.65, .8), (.88, .98))]; out = []
    for name, x0, y0, x1, y1 in STROKES[s]:
        t = np.linspace(0, 1, 160); u, v = ((x0 + (x1 - x0) * t) / U + ALEAD) * AOS, (R.UP - (y0 + (y1 - y0) * t) / U) * AOS; i, j = u.astype(int), v.astype(int); f, g = u - i, v - j; L = np.hypot(x1 - x0, y1 - y0)
        c = np.stack([p[j, i] * (1 - f) * (1 - g) + p[j, i + 1] * f * (1 - g) + p[j + 1, i] * (1 - f) * g + p[j + 1, i + 1] * f * g for p in S]); w = (c > INKED).sum(1) * L / 160; out.append(dict(sort=s, stroke=name, light_to_heavy=[round(float(np.median(w[q])), 1) for q in groups]))
    return out


def path(C, fine=.15): return ''.join('M' + 'L'.join(f'{x:.1f} {y:.1f}' for x, y in cv2.approxPolyDP(np.asarray(c, np.float32).reshape(-1, 1, 2), fine, True)[:, 0]) + 'Z' for c in C)


def weights(s='n'):
    S = np.load(f'work/ink/{s}.npy', mmap_mode='r'); o = np.argsort([(p > INKED).sum() for p in S]); n = len(o) // 8
    return dict(sort=s, **{w: path([smooth(resample(c, 2.), 1.5) for c in contours(np.median(S[np.sort(q)], 0) / 200, AOS, R.UP, ALEAD, U, min_area=350)], .3) for w, q in (('light', o[5:5 + n]), ('heavy', o[-n - 5:-5]))})


def figure(s='E', steps=(0, 6, 12, 18, 24), z=2):
    """The sharpened letter with all its ink, and how it looks after rounding by so many units; paths in font units, y up."""
    cs = average(s); X, _ = punch.unprint(cs, punch.ROUND); F = [punch.flat(punch.draw(x)) for x in X]; a = np.vstack(F); x0, y0 = a.min(0) - 80; w, h = ((np.ptp(a, 0) + 160) * z).astype(int); m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(m, [np.round((f - (x0, y0)) * z * 16).astype(np.int32) for f in F], 255, cv2.LINE_AA, 4); out = {}
    for t in steps:
        if t == 0: out[0] = path(F); continue
        b = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), t * z); v = np.pad(b, 1); out[t] = path([(c[:, ::-1] - 1) / z + (x0, y0) for c in find_contours(v, .5)])
    return dict(sort=s, steps=out, average=path(cs))


def main():
    sorts = sorted(set(CORNERS) | set(STROKES)); seen = stacks(sorts)
    with ProcessPoolExecutor(4) as ex:
        C = dict(ex.map(corners, CORNERS)); T = sum(ex.map(strokes, STROKES), []); by = defaultdict(lambda: ([], []))
        for sig, r in ex.map(again, [(s, g) for g in SIGMA for s in AGAIN]):
            for a, b in zip(by[sig], r): a += b
    m = lambda v: round(float(np.median(v)), 2); A = [dict(rounding=g, outer=m(by[g][0]), inner=m(by[g][1]), outer_rms=round(float(np.mean(np.square(by[g][0])) ** .5), 2), inner_rms=round(float(np.mean(np.square(by[g][1])) ** .5), 2), corners=[len(by[g][0]), len(by[g][1])]) for g in SIGMA]
    json.dump(dict(seen=seen, corners=C, again=A, again_letters=len(AGAIN), strokes=T, weights=weights(), figure=figure()), open('research/ink.json', 'w'), indent=1)
    for s, c in C.items(): print(s, c['prints'], c['sd'], [(g['gain'], g['outer'], g['inner']) for g in c['groups']][::7])
    for a in A: print(a)
    for t in T: print(t)


if __name__ == '__main__': main()
