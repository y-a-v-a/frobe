"""Hyphens stand only at line ends and are nothing but a stroke, so templates confuse them with each other and with dirt.
Here they are found by geometry: a lone stroke right after the last letter of a Latin line, sorted by slope and length
(units of 1/1000 em, from the second moments of the ink). There are two sloped and two steep kinds, plus a mid-length sloped one.
Replaces the hyphen/slash entries of work/inst.pkl. Writes research/hyphens.json.
"""
import json, pickle, numpy as np
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
KIND = {'hyphen': (18, 45, 180, 330), 'hyphen_2': (18, 45, 350, 412), 'hyphen_3': (18, 45, 420, 500), 'slash_2': (53, 66, 335, 435), 'slash': (66, 78, 440, 535)}   # slope from, to; length from, to
NAMES = set(KIND)


def find(a):
    p, lines = a; z = np.load(f'work/seg/si_{p:04d}.npz'); m = json.load(open(f'work/seg/si_{p:04d}.json')); ink = z['ink'].astype(np.float32) / 255 * 1.2; B = defaultdict(list); out = []
    for b in m['blobs']: B[b[6]].append(b)
    for ln, e in lines:
        k = e['s'] / 1000
        for i, x, y, w, h, area, _, base in B[ln]:
            if not (-4 < x - e['right'] < 30 and area > 25 and 8 < h < 65 and w > 6) or i in e['ids']: continue
            c = np.where(z['lab'][y:y + h, x:x + w] == i, ink[y:y + h, x:x + w], 0); yy, xx = np.nonzero(c > .6)
            if len(xx) < 25: continue
            ev, vec = np.linalg.eigh(np.cov(xx, yy)); d = vec[:, 1]; ang = float(np.degrees(np.arctan2(-d[1] * np.sign(d[0]), abs(d[0])))); le, th = [float(np.sqrt(12 * max(v, 1e-3)) / k) for v in (ev[1], ev[0])]; cy = (base - y - h / 2) / k
            if le < 2.2 * th or not 60 < cy < 330: continue
            out.append(dict(page=p, line=ln, slope=ang, length=le, thick=th, item=dict(page=p, line=ln, x=x, y=y, w=w, h=h, area=area, base=base, s=e['s'], ids=[i], score=1., margin=1., right=x + w, dotdx=None)))
    return out


if __name__ == '__main__':
    I = [i for i in pickle.load(open('work/inst.pkl', 'rb')) if i['sort'] not in NAMES]; last = {}
    for i in I:
        if i['sort'][0] not in '?-': q = (i['page'], i['line']); last[q] = i if q not in last or i['right'] > last[q]['right'] else last[q]
    P = defaultdict(list)
    for (p, l), e in last.items(): P[p].append((l, e))
    with ProcessPoolExecutor(4) as ex: S = [s for r in ex.map(find, sorted(P.items())) for s in r]
    n = Counter(); rows = []
    for s in S:
        c = next((c for c, (a, b, l, r) in KIND.items() if a <= s['slope'] < b and l <= s['length'] < r), None); rows.append([s['page'], round(s['slope'], 1), round(s['length']), c])
        if c: I.append(dict(s['item'], sort=c)); n[c] += 1
    print(len(S), 'strokes', dict(n)); pickle.dump(I, open('work/inst.pkl', 'wb')); json.dump(dict(count=dict(n), kinds=KIND, strokes=rows), open('research/hyphens.json', 'w'))
