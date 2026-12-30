"""Averaged impressions + recovered metal metrics -> work/draft/Frobe-OG.ufo or Frobe-Punch.ufo (attested glyphs only; supplement.py and compose.py add the rest, hand.py moves it into sources/).

OG: every outline is the 50 % ink edge of the median impression. Nothing is straightened, harmonised or optically corrected.
Punch: the same impressions, led back towards the metal by punch.py. Widths and positions are the same in both.
"""
import glob, json, os, sys, numpy as np, cv2, ufoLib2
from concurrent.futures import ProcessPoolExecutor
import accents, punch
from cut import CUT, DRAFT, EVIDENCE
from outline import contours, area, fit
from average import AOS, ALEAD
import register as R
from sorts import SORT
U = 1000 / 84
MIN_AREA = 350                                                              # specks and pinholes below this many square units are paper, not type


def outline(name, dx, dy, thin=0., n=360, img=None, k=1., lean=0.):
    """Average of sort `name` -> list of contours, each a list of (P0, C1, C2) nodes, in font units. k: the image was scaled by this much. Punch adds (corner?, straight?) to the nodes.
    lean: what a stem of STEM units loses on either side, and thinner strokes in proportion: for letters that will be enlarged."""
    z = np.load(f'work/avg/{name}.npz') if img is None else None; m = z['med'] if img is None else img
    if CUT == 'Punch' and name == 'g' and img is None:                       # the hairline between its halves, from the prints that have it (link.py)
        x, y = ((158 - dx) / U + ALEAD) * AOS, (R.UP - (45 - dy) / U) * AOS; v, u = np.indices(m.shape); w = np.clip(1.5 - np.hypot(u - x, v - y) * U / AOS / 40, 0, 1); m = m * (1 - w) + np.load('work/link_g.npz')['med'] * w
    for a, b, *much in punch.HAND.get(name, {}).get('ink', ()) if CUT == 'Punch' else ():
        v, u = np.indices(m.shape); m = m + (much or [.6])[0] * np.exp(-((u - ((a - dx) / U + ALEAD) * AOS) ** 2 + (v - (R.UP - (b - dy) / U) * AOS) ** 2) * (U / AOS / 12) ** 2 / 2)
    if CUT == 'Punch': return punch.outline(contours(m, AOS, R.UP, ALEAD, U, min_area=MIN_AREA), dx, dy, thin, n, k, name, lean)
    e = max(9.5 / n ** .5, .7) / .7                                          # expected error of the averaged edge, 9.5 / sqrt(n) units (halves.py); 1 = as good as it gets
    if n < 100: m = cv2.GaussianBlur(m, (0, 0), min(3., .55 * e))             # smooth as much as the evidence is uncertain, and no more
    cs = contours(m, AOS, R.UP, ALEAD, U, min_area=MIN_AREA)
    if sum(area(c) for c in cs) < 0: cs = [c[::-1] for c in cs]
    cs.sort(key=lambda c: -abs(area(c))); out = []; worst = 0.; pre, tan, tol = 1.8 * e ** .6, 2.2 * e ** .45, 1.6 * e ** .35
    if lean: at = np.array([dx, dy]); a = np.vstack(cs) + at; b = np.vstack([np.roll(c, -1, 0) for c in cs]) + at; thin = lambda P, N: lean * punch.weight(P, N, a, b)[:, None]
    for c in cs:
        nodes, w = fit(c + np.array([dx, dy]), tol=tol, pre=pre, tan=tan, thin=thin); worst = max(worst, w); out.append(nodes)
    return out, worst


def start_low(nodes):
    k = min(range(len(nodes)), key=lambda i: (round(nodes[i][0][1]), nodes[i][0][0])); return nodes[k:] + nodes[:k]


def to_glyph(g, cs):
    from ufoLib2.objects import Contour, Point
    handles = lambda q: [Point(round(q[1][0]), round(q[1][1])), Point(round(q[2][0]), round(q[2][1]))]
    for nodes in cs:
        nodes = start_low(nodes); at = [tuple(map(round, q[0])) for q in nodes]; nodes = [q for q, a, b in zip(nodes, at, at[1:] + at[:1]) if a != b]; n = len(nodes); c = Contour()      # no two nodes on one spot
        for i in range(n):
            p0, corner, before = nodes[i][0], *(nodes[i][3:4] or (False,)), nodes[i - 1]; line = len(before) > 3 and before[4]
            if i and not line: c.points += handles(before)
            c.points.append(Point(round(p0[0]), round(p0[1]), 'line' if line else 'curve', smooth=not corner))
        if not (len(nodes[-1]) > 3 and nodes[-1][4]): c.points += handles(nodes[-1])
        g.contours.append(c)


def job(a):
    sort, f, m, gain = a; n = int(np.load(f)['n'])
    cs, w = outline(f.split('/')[-1][:-4], m['left'], -m['base'], thin=gain if abs(gain) > 1 and n < 60 else 0., n=n)
    return sort, cs, w


if __name__ == '__main__':
    M = json.load(open('research/metrics.json')); G = json.load(open('research/impression.json')); jobs = []
    for f in sorted(glob.glob('work/avg/*.npz')):
        s = str(np.load(f)['sort'])
        if s in SORT and s in M['sorts']: jobs.append((s, f, M['sorts'][s], G.get(s, 0.)))
        else: print('skipped', s)
    font = ufoLib2.Font(); ev = {}
    with ProcessPoolExecutor(4) as ex:
        for s, cs, w in ex.map(job, jobs):
            name, uni, note = SORT[s]; g = font.newGlyph(name); m = M['sorts'][s]; g.width = round(m['width'])
            if uni: g.unicodes = [uni]
            to_glyph(g, cs); z = np.load([f for q, f, _, _ in jobs if q == s][0])
            ev[name] = dict(sort=s, note=note, status='attested', seen=int(z['total']), averaged=int(z['n']), left=m['nL'], right=m['nR'], lsb=m['lsb'], rsb=m['rsb'], base_sd=m['base_sd'], gain=G.get(s, 0.), fit=round(w, 2), nodes=sum(map(len, cs)), borrowed=m.get('borrowed'))
    sp = font.newGlyph('space'); sp.width = round(M['space']); sp.unicodes = [32, 0xA0]; ev['space'] = dict(status='attested', note='median of the word spaces', seen=20748)
    accents.draw(font, ev, outline, to_glyph)                                 # the Greek accents and the mu
    os.makedirs(os.path.dirname(DRAFT), exist_ok=True); font.save(DRAFT, overwrite=True); json.dump(ev, open(EVIDENCE, 'w'), indent=1)
    print(len(font), 'glyphs, worst fit', max(e.get('fit', 0) for e in ev.values()), 'nodes', sum(e.get('nodes', 0) for e in ev.values()))
    b = {g.name: g.getBounds(font) for g in font if len(g.contours)}
    print('top', sorted(((round(v.yMax), k) for k, v in b.items()), reverse=True)[:12]); print('bottom', sorted((round(v.yMin), k) for k, v in b.items())[:12])
    for c in 'xnouHEIOdlbhpq': print(c, b[c].yMin, b[c].yMax, end=' | ')
