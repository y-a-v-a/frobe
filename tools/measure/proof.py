"""Draw glyph outlines over their averaged impression. proof.py out.png glyph glyph ..."""
import json, sys, numpy as np, cv2, ufoLib2
from average import AOS, ALEAD
import register as R
U = 1000 / 84


def bez(a, b, c, d, n=16):
    t = np.linspace(0, 1, n)[:, None]; return (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d


def segs(c):
    p = [(q.x, q.y, q.type) for q in c.points]; k = next(i for i, q in enumerate(p) if q[2]); p = p[k:] + p[:k] + [p[k]]; out = []; cur = np.array(p[0][:2], float); off = []
    for x, y, t in p[1:]:
        v = np.array([x, y], float)
        if t is None: off.append(v)
        else: out.append((cur, *(off if len(off) == 2 else (cur, v)), v)); cur = v; off = []
    return out


def proof(font, M, ev, name, sc=.8, W=900, H=1000, top=800, handles=True):
    g = font[name]; e = ev.get(name, {}); im = np.full((int(H * sc), int(W * sc), 3), 255, np.uint8); x0 = 90; f = lambda p: (int(round((p[0] + x0) * sc * 16)), int(round((top - p[1]) * sc * 16)))
    if e.get('sort'):
        z = np.load('work/avg/%s.npz' % e['sort'].replace('~', '_tilde').replace('^', '_hook')); m = M['sorts'][e['sort']]; k = U / AOS * sc
        A = np.float32([[k, 0, (m['left'] - ALEAD * U + x0) * sc], [0, k, (top + m['base'] - R.UP * U) * sc]]); im = np.repeat((255 - 120 * np.clip(cv2.warpAffine(z['med'], A, (im.shape[1], im.shape[0]), flags=cv2.INTER_LINEAR), 0, 1)).astype(np.uint8)[..., None], 3, 2)
    for y in (0,): cv2.line(im, (0, int(top * sc)), (im.shape[1], int(top * sc)), (200, 200, 200), 1)
    for x in (0, g.width): cv2.line(im, (int((x + x0) * sc), 0), (int((x + x0) * sc), im.shape[0]), (230, 170, 90), 1)
    for c in g.contours:
        for a, b, d, e_ in segs(c):
            cv2.polylines(im, [np.array([f(q) for q in bez(a, b, d, e_)])], False, (30, 30, 220), 1, cv2.LINE_AA, 4)
            if handles:
                cv2.line(im, f(a), f(b), (210, 150, 40), 1, cv2.LINE_AA, 4); cv2.line(im, f(e_), f(d), (210, 150, 40), 1, cv2.LINE_AA, 4); x, y = f(a); cv2.circle(im, (x // 16, y // 16), 3, (30, 120, 0), -1, cv2.LINE_AA)
    cv2.putText(im, name, (6, 18), 0, .55, 0, 1, cv2.LINE_AA); return im


if __name__ == '__main__':
    font = ufoLib2.Font.open('sources/Frobe-Regular.ufo'); M = json.load(open('research/metrics.json')); ev = json.load(open('research/evidence.json')); L = [proof(font, M, ev, n) for n in sys.argv[2:]]; n = 4
    while len(L) % n: L.append(np.full_like(L[0], 255))
    cv2.imwrite(sys.argv[1], np.vstack([np.hstack(L[i:i + n]) for i in range(0, len(L), n)]))
