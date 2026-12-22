"""Sub-pixel registration of every sort instance to a running class mean (all pages, several rounds).

Coordinates: em = 1 line pitch = 84 units ("pt84"), oversampled by OS. Window: LEAD left of the blob, UP above baseline.
Writes work/reg.pkl (instance -> dx, dy, ncc, gain) and work/tmpl.npz (class means).
"""
import sys, pickle, numpy as np, cv2, time
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from blobs import PITCH

OS, UP, DOWN, LEAD = 3, 80, 36, 12
_pg = {}


def page(p, copy='si'):
    if p >= 10000: copy, p = 'top', p - 10000                               # a colon from a running head, see colons.py
    if (copy, p) not in _pg:
        _pg.clear(); z = np.load(f'work/seg/{copy}_{p:04d}.npz'); _pg[copy, p] = (z['ink'].astype(np.float32) / 255 * 1.2, z['lab'])
    return _pg[copy, p]


def source(ink, lab, it, m=16):
    """Crop around the instance with every other blob removed. Returns crop and its offset."""
    s = it['s'] / PITCH
    x0 = max(int(it['x'] - m * s), 0); x1 = int(it['right'] + m * s); y0 = max(int(it['base'] - 84 * s), 0); y1 = int(it['base'] + 40 * s)
    L = lab[y0:y1, x0:x1]; own = np.isin(L, it['ids']); mask = cv2.dilate(own.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & (own | (L == 0))
    return ink[y0:y1, x0:x1] * mask, x0, y0


def warp(src, x0, y0, it, W, dx=0., dy=0., os=OS, lead=LEAD):
    """Output pixel (u,v) samples type coordinate (u/os-LEAD+dx, v/os-UP+dy) relative to (blob left, fitted baseline)."""
    s = it['s'] / PITCH; k = s / os
    M = np.float32([[k, 0, it['x'] - x0 + (dx - lead) * s + (k - 1) / 2], [0, k, it['base'] - y0 + (dy - UP) * s + (k - 1) / 2]])
    return cv2.warpAffine(src, M, (int(W * os), (UP + DOWN) * os), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderValue=0)


def lk(src, x0, y0, it, W, T, pre, n=5):
    gx, gy, A = pre; dx, dy = it.get('dx', 0.), it.get('dy', 0.); g = 1.
    for i in range(n):
        P = warp(src, x0, y0, it, W, dx, dy); P = cv2.GaussianBlur(P, (0, 0), OS * .5)
        g = float((P * T).sum() / max((P * P).sum(), 1e-6)); e = g * P - T
        b = np.array([(gx * e).sum(), (gy * e).sum()]); d = np.linalg.solve(A, b); d = np.clip(d / OS, -1.2, 1.2)
        dx -= d[0]; dy -= d[1]
        if abs(dx) > 7 or abs(dy) > 9: return None
        if np.abs(d).max() < .01: break
    n_ = float((P * T).sum() / np.sqrt((P * P).sum() * (T * T).sum() + 1e-9))
    return dx, dy, n_, g


def work(a):
    p, items, first, copy, tag = a; ink, lab = page(p, copy)
    z = np.load(f'work/tmpl{tag}.npz') if not first else None; sums = {}; res = []
    pre = {}
    for idx, it in items:
        c = it['sort']; W = it['W']; src, x0, y0 = source(ink, lab, it)
        if first: dx = dy = 0.; q = 1.; g = 1.
        else:
            if c not in pre:
                T = cv2.GaussianBlur(z[c], (0, 0), OS * .5); gx = cv2.Sobel(T, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(T, cv2.CV_32F, 0, 1, ksize=3) / 8
                A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]]) + np.eye(2) * 1e-3; pre[c] = (T, (gx, gy, A))
            r = lk(src, x0, y0, it, W, pre[c][0], pre[c][1])
            if r is None: res.append((idx, 0, 0, 0, 0)); continue
            dx, dy, q, g = r
        res.append((idx, dx, dy, q, g))
        if first or q > it.get('thr', .955):
            P = warp(src, x0, y0, it, W, dx, dy); S = sums.setdefault(c, [np.zeros_like(P), 0]); S[0] += P; S[1] += 1
    return res, sums


def sfx(copy): return '' if copy == 'si' else '_' + copy


def widths(I):
    W = {}
    by = defaultdict(list)
    for it in I: by[it['sort']].append((it['right'] - it['x']) * PITCH / it['s'])
    for c, w in by.items(): W[c] = int(np.ceil(min(np.percentile(w, 98), 140) + 2 * LEAD + 2))
    return W


if __name__ == '__main__':
    copy = sys.argv[2] if len(sys.argv) > 2 else 'si'; S_ = sfx(copy); extra = sys.argv[3].split(',') if len(sys.argv) > 3 else None; tag = S_ + ('_x' if extra else '')
    I = pickle.load(open(f'work/inst{S_}.pkl', 'rb')); cnt = Counter(i['sort'] for i in I)
    ok = {c for c, n in cnt.items() if n >= 3 and '+' not in c and c[0] not in '?-' and c not in ('zgreek', 'gbot', 'gtop', 'slash')}
    if extra: ok = set(extra)                                               # register a few sorts later and add them to reg.pkl
    I = [i for i in I if i['sort'] in ok]; W = widths(I)
    for i in I: i['W'] = W[i['sort']]
    pages = defaultdict(list)
    for k, it in enumerate(I): pages[it['page']].append((k, it))
    rng = np.random.default_rng(1); pick = defaultdict(list)
    for k, it in enumerate(I): pick[it['sort']].append(k)
    sub = {k for c, v in pick.items() for k in (v if len(v) <= 1600 else rng.choice(v, 1600, replace=False))}
    allp = pages; subp = {p: [(k, it) for k, it in v if k in sub] for p, v in pages.items()}
    R = int(sys.argv[1]) if len(sys.argv) > 1 else 5; old = {}
    for rnd in range(R):                                                    # templates settle on a sample; last round registers everything
        t = time.time(); tot = {}; pages = allp if rnd == R - 1 else subp
        with ProcessPoolExecutor(4) as ex:
            for res, sums in ex.map(work, [(p, v, rnd == 0, copy, tag) for p, v in sorted(pages.items())]):
                for idx, dx, dy, q, g in res: I[idx].update(dx=dx, dy=dy, q=q, g=g)
                for c, (S, n) in sums.items():
                    T = tot.setdefault(c, [np.zeros_like(S), 0]); T[0] += S; T[1] += n
        old.update({c: S / n for c, (S, n) in tot.items()}); np.savez(f'work/tmpl{tag}.npz', **old)
        q = np.array([i['q'] for i in I if 'q' in i])
        for c, v in pick.items():                                           # next round averages the better 60 % of each sort
            qq = [I[k]['q'] for k in v if 'q' in I[k]]
            for k in v: I[k]['thr'] = float(np.percentile(qq, 40)) if rnd else .9
        print(rnd, round(time.time() - t, 1), 's  ncc median', np.median(q), ' >.955:', (q > .955).mean(), flush=True)
    if extra: I = [i for i in pickle.load(open(f'work/reg{S_}.pkl', 'rb')) if i['sort'] not in ok] + I
    pickle.dump(I, open(f'work/reg{S_}.pkl', 'wb'))
