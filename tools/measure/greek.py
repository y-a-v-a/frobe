"""The accents of the Greek type, which faces the Latin on every page: marks above (and hooks below) the Greek letters.
greek.py find     every loose mark in the Greek column -> work/greek.npz (patches and places)
greek.py label    names letter and accent with research/greek_templates.npz (means of clusters named by eye) -> work/inst_greek.pkl
                  (one letter with one accent can be several sorts: a_smooth, a_smooth_2 ...) and says so in research/greek_versions.json
then register.py 4 greek and average.py greek, as for the Latin
greek.py control  the same measurement on something that is one piece for certain: the dot of the Latin i over its stem
greek.py compare  checks those versions by shape: letters and accents of two averages laid over each other
"""
import sys, json, pickle, numpy as np, cv2
from collections import defaultdict, Counter
from concurrent.futures import ProcessPoolExecutor
from blobs import load, PITCH
from pages import usable, robust_line, eval_line
MW, MH, LO, HI = 60, 64, 20, 84                                             # window around a mark: 60 wide, 20 to 84 above the baseline (84 = one line)
MOST = 1500                                                                 # prints of one sort to register; the average takes the best of them
X0, X1 = .13, .53                                                           # where the Greek column can stand, as parts of the width


def lines(m, lab):
    """Baselines of the Greek: started from the Latin ones, which stand level with them, and fitted to the feet of the Greek letters."""
    k = PITCH / m['scale']; W = lab.shape[1]; n, L, st, _ = cv2.connectedComponentsWithStats((lab > 0).astype(np.uint8), connectivity=8); b = st[1:]; b = b[(b[:, 0] > X0 * W) & (b[:, 0] + b[:, 2] < X1 * W) & (b[:, 4] * k * k > 14)]; out = []
    bot = (b[:, 1] + b[:, 3]).astype(float); mid = b[:, 0] + b[:, 2] / 2; tall = b[:, 3] * k
    for j, l in enumerate(m['lines']):
        y = eval_line(l['fit'], l['fit']['x0'] - l['fit']['sx']); o = (np.abs(bot - y) * k < 14) & (tall > 24) & (tall < 70)
        f = robust_line(mid[o], bot[o], deg=1, tol=2.2 / k) if o.sum() > 8 else None
        if f and f['n'] > 7 and f['rms'] * k < 1.6: out.append((j, f))
    return out


def one(p):
    m, ink, lab = load('si', p); k = PITCH / m['scale']; W = lab.shape[1]; n, L, st, _ = cv2.connectedComponentsWithStats((ink > .5).astype(np.uint8), connectivity=8); ls = lines(m, lab); F, R = [], []
    if not ls: return F, R
    b = [(i, *st[i]) for i in range(1, n) if X0 * W < st[i][0] < X1 * W and st[i][4] * k * k > 9]; mid = (min(q['x0'] - q['sx'] for _, q in ls) + max(q['x0'] + q['sx'] for _, q in ls)) / 2
    Y = np.array([[eval_line(f, x + w / 2) for _, f in ls] for i, x, y, w, h, a in b])
    for (i, x, y, w, h, a), ys in zip(b, Y):
        up = (ys - (y + h)) * k; j = int(np.argmin(np.where(up > 26, up, 1e9)))                               # the line it stands above
        if not (26 < up[j] < 66 and (ys[j] - y) * k < 92 and w * k < 46 and h * k < 34): continue
        base = ys[j]; par = [(abs(q[1] + q[3] / 2 - x - w / 2), q) for q, qy in zip(b, Y) if q[0] != i and -8 < (qy[j] - (q[2] + q[4])) * k < 12 or (q[0] != i and (qy[j] - (q[2] + q[4])) * k <= -8 and (qy[j] - q[2]) * k > 20)]
        par = min(par, key=lambda t: t[0])[1] if par else (0, 0, 0, 0, 0, 0)
        x0, x1, y0, y1 = max(x - 3, 0), x + w + 3, max(y - 3, 0), y + h + 3; own = cv2.dilate((L[y0:y1, x0:x1] == i).astype(np.float32), np.ones((3, 3))); c = m['scale'] / PITCH
        M = np.float32([[c, 0, x + w / 2 - x0 - MW / 2 * c], [0, c, base - y0 - HI * c]]); F.append(cv2.warpAffine(ink[y0:y1, x0:x1] * own, M, (MW, MH), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP).ravel()); R.append((p, i, x, y, w, h, a, base, m['scale'], *par, ls[j][0]))
    return F, R


def centred(e, c, w, h, x=None, y=None):
    """Patch of w x h around the centre of mass (or a given line) at normal scale; also returns the centre."""
    t = e.sum(); yy, xx = np.mgrid[:e.shape[0], :e.shape[1]]; X, Y = (e * xx).sum() / t, (e * yy).sum() / t
    M = np.float32([[c, 0, X - w / 2 * c], [0, c, Y - h / 2 * c if y is None else y]]); return cv2.warpAffine(e, M, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP), X, Y


def pairs(a):
    """Letter and mark of every place on a page, each as a patch, with the labels of the segmentation."""
    p, R = a; m, ink, lab = load('si', p); c = m['scale'] / PITCH; k = 1 / c; out = []
    for r in R:
        x, y, w, h = r[10:14]
        if r[9] == 0 or not 8 < w * k < 62 or not 8 < h * k < 70: continue
        x0, y0, x1, y1 = [int(t) for t in (max(min(x, r[2]) - 4, 0), max(min(y, r[3]) - 4, 0), max(x + w, r[2] + r[4]) + 4, max(y + h, r[3] + r[5]) + 4)]; S = ink[y0:y1, x0:x1]; Q = lab[y0:y1, x0:x1]; ids = []
        for u, v, a, b in ((x, y, w, h), r[2:6]):
            q = Q[int(v) - y0:int(v + b) - y0, int(u) - x0:int(u + a) - x0]; q = q[q > 0]; ids.append(int(np.bincount(q).argmax()) if q.size else 0)
        if 0 in ids or ids[0] == ids[1]: continue
        part = [S * cv2.dilate((Q == i).astype(np.float32), np.ones((3, 3))) for i in ids]; L, X, Y = centred(part[0], c, 64, 72, y=r[7] - y0 - 44 * c); A, U, V = centred(part[1], c, 40, 48)
        out.append((L.ravel(), A.ravel(), dict(page=p, line=int(r[15]), x=int(min(x, r[2])), y=int(min(y, r[3])), right=int(max(x + w, r[2] + r[4])), base=float(r[7]), s=float(r[8]), ids=ids, off=((U - X) * k, (Y - V) * k))))
    return out


def label():
    z = np.load('work/greek.npz'); T = np.load('research/greek_templates.npz'); by = defaultdict(list); unit = lambda a: a / np.maximum(np.linalg.norm(a, axis=1, keepdims=True), 1e-6); tl, ta = (unit(T[t].astype(np.float32)) for t in ('letters', 'marks')); I = []
    for r in z['R']: by[int(r[0])].append(r)
    with ProcessPoolExecutor(4) as ex:
        for o in ex.map(pairs, sorted(by.items()), chunksize=4):
            if not o: continue
            a, b = (unit(np.array([t[n] for t in o], np.float32)) for n in (0, 1)); a, b = a @ tl.T, b @ ta.T; n = Counter(t[2]['ids'][0] for t in o)
            for t, u, v in zip(o, a, b): t[2].update(sort=f"{T['letter_names'][u.argmax()]}_{T['mark_names'][v.argmax()]}", ql=float(u.max()), qa=float(v.max()), alone=n[t[2]['ids'][0]] == 1); I.append(t[2])
    ok = [i for i in I if i['alone'] and i['ql'] > .9 and i['qa'] > .85 and '?' not in i['sort']]; by = defaultdict(list); rng = np.random.default_rng(2); found = {}
    for i in ok: by[i['sort']].append(i)
    for s, v in sorted(by.items()):
        if len(v) > 300: found[s] = versions(s, v)
    np.savez('work/greek_off.npz', **{s: np.array([[i['off'][0] * 1000 / PITCH, i['off'][1] * 1000 / PITCH, i['page'], (0 if not i['sort'] else 1 if i['sort'] == s else int(i['sort'][len(s) + 1:]))] for i in v]) for s, v in by.items()})      # place of the accent, page, version (0: in no clump)
    json.dump(found, open('research/greek_versions.json', 'w'), indent=0); ok = [i for i in ok if i['sort']]; by = defaultdict(list); [by[i['sort']].append(i) for i in ok]; json.dump({s: len(v) for s, v in sorted(by.items())}, open('research/greek.json', 'w'), indent=0)
    few = [v[j] for v in by.values() if len(v) > 40 for j in sorted(rng.permutation(len(v))[:MOST])]; pickle.dump(few, open('work/inst_greek.pkl', 'wb')); print(len(few), 'to average;', len(I), 'pairs,', len(ok), 'kept', sorted(Counter(i['sort'] for i in ok).items(), key=lambda t: -t[1]))


def mixture(X, k):
    """k round clumps of one common spread, plus 3 % litter. Returns the Bayesian information criterion, centres, spread, shares."""
    best = None
    for seed in range(6):
        r = np.random.default_rng(seed); m = X[r.choice(len(X), 1)]
        while len(m) < k: q = ((X[:, None] - m[None]) ** 2).sum(2).min(1); m = np.vstack([m, X[r.choice(len(X), p=q / q.sum())]])      # start with centres that lie apart
        v = 100.; w = np.full(k, .97 / k)
        for _ in range(150):
            d = ((X[:, None] - m[None]) ** 2).sum(2); P = w * np.exp(-d / 2 / v) / (2 * np.pi * v); t = P.sum(1) + .03 / 4e4; R = P / t[:, None]; n = R.sum(0) + 1e-9; m = R.T @ X / n[:, None]; v = max((R * d).sum() / n.sum() / 2, 16.); w = .97 * n / n.sum()
        b = 3 * k * np.log(len(X)) - 2 * np.log(t).sum()
        if best is None or b < best[0]: best = b, m, v ** .5, w / .97
    return best


def versions(sort, v):
    """One letter with one accent can be several sorts. In each, the accent has a place of its own, fixed to a few thousandths: the places
    form clumps. The largest clump keeps the name, the others become _2 and _3, prints in no clump are dropped."""
    A = np.array([i['off'] for i in v]) * 1000 / PITCH; near = np.hypot(*(A - np.median(A, 0)).T) < 120; X = A[near]; X = X[np.random.default_rng(0).choice(len(X), min(2500, len(X)), replace=False)]; fit = mixture(X, 1)
    for k in (2, 3, 4):
        f = mixture(X, k); gap = min(np.hypot(*(p - q)) for i, p in enumerate(f[1]) for q in f[1][:i])
        if fit[0] - f[0] > 40 and f[3].min() > .05 and gap > 2.2 * f[2]: fit = f      # must explain more, be more than litter, and stand apart
    o = np.argsort(-fit[3]); d = np.hypot(*(A[:, None] - fit[1][o][None]).transpose(2, 0, 1)); j = d.argmin(1); hit = d.min(1) < 2.5 * fit[2]
    for i, a, b in zip(v, j, hit): i['sort'] = (sort + (f'_{a + 1}' if a else '')) if b else ''
    return dict(spread=round(float(fit[2]), 1), at=fit[1][o].round(1).tolist(), n=[int((hit & (j == a)).sum()) for a in range(len(o))], loose=int((~hit).sum()))


def loose(a):
    """Pairs of dots over iota and upsilon, the mu, and the raised point: found by place and size, the mu also by its shape."""
    p, R, T = a; m, ink, lab = load('si', p); k = PITCH / m['scale']; c = 1 / k; W = lab.shape[1]; n, L, st, _ = cv2.connectedComponentsWithStats((ink > .5).astype(np.uint8), connectivity=8); ls = lines(m, lab); out = []
    if not ls: return out
    def own(x, y, w, h): q = lab[y:y + h, x:x + w][L[y:y + h, x:x + w] == L0[0]]; q = q[q > 0]; return int(np.bincount(q).argmax()) if q.size else 0
    L0 = [0]; item = lambda sort, b, base, ids: dict(sort=sort, page=p, line=-1, x=int(min(t[0] for t in b)), y=int(min(t[1] for t in b)), right=int(max(t[0] + t[2] for t in b)), base=float(base), s=m['scale'], ids=ids, alone=True)
    dots = [r for r in R if r[6] * k * k < 70 and r[4] * k < 11 and r[5] * k < 13 and r[6] * k * k > 12]
    for a in dots:                                                           # two dots side by side over one letter
        for b in dots:
            if 8 < (b[2] - a[2]) * k < 21 and abs(b[3] + b[5] / 2 - a[3] - a[5] / 2) * k < 3.5:
                ids = []
                for r in (a, b): L0[0] = int(r[1]); ids.append(own(*map(int, r[2:6])))
                if all(ids): out.append(item('dots', [a[2:6], b[2:6]], a[7], ids))
    for i in range(1, n):
        x, y, w, h, area = st[i]
        if not G0 * W < x < X1 * W: continue
        ys = np.array([eval_line(f, x + w / 2) for _, f in ls]); j = int(np.argmin(np.abs(ys - y - h / 2))); b = ys[j]; top, bot = (b - y) * k, (b - y - h) * k; L0[0] = i
        if 24 < top < 44 and -36 < bot < -10 and 26 < w * k < 50:
            x0, y0, x1, y1 = max(x - 3, 0), max(y - 3, 0), x + w + 3, y + h + 3; o = cv2.dilate((L[y0:y1, x0:x1] == i).astype(np.float32), np.ones((3, 3))); P, _, _ = centred(ink[y0:y1, x0:x1] * o, c, 64, 84, y=b - y0 - 48 * c); q = float((P * T).sum() / np.sqrt((P * P).sum() * (T * T).sum()))
            if q > .9 and own(x, y, w, h): out.append(dict(item('mu', [(x, y, w, h)], b, [own(x, y, w, h)]), ql=q))
    return out


G0 = .16


def more():
    """Adds the sorts of loose() to work/inst_greek.pkl."""
    z = np.load('work/greek.npz')['R']; T = np.load('research/greek_templates.npz')['mu'].astype(np.float32) / 200; by = defaultdict(list); [by[int(r[0])].append(r) for r in z]
    with ProcessPoolExecutor(4) as ex: I = [i for r in ex.map(loose, [(p, v, T) for p, v in sorted(by.items()) if p % 3 == 0], chunksize=3) for i in r]
    old = [i for i in pickle.load(open('work/inst_greek.pkl', 'rb')) if i['sort'] not in ('dots', 'mu')]; pickle.dump(old + I, open('work/inst_greek.pkl', 'wb')); print(Counter(i['sort'] for i in I))


def compare():
    """Overlap (common ink through all ink) of letter and accent between the averages of two versions, each moved to its best fit. Halves of one version agree to about .95."""
    from accents import parts
    V = json.load(open('research/greek_versions.json')); Q = lambda s: [cv2.warpAffine((z > .5).astype(np.uint8) * m, np.float32([[1, 0, 200 - np.average(np.where(z * m > .5)[1])], [0, 1, 200 - np.average(np.where(z * m > .5)[0])]]), (400, 400)) for z in [np.load(f'work/avg/{s}.npz')['med'].astype(np.float32)] for m, _ in parts(z)]
    def fit(a, b): return max((lambda c: np.minimum(a, c).sum() / np.maximum(a, c).sum())(np.roll(b, (y, x), (0, 1))) for y in range(-6, 7) for x in range(-6, 7))
    for s, v in V.items():
        v.pop('same', None); punch = [1]                                     # a punch of its own if the letter differs too; the same letter under another accent is a worn accent
        names = [s] + [f'{s}_{j + 1}' for j in range(1, len(v['n'])) if v['n'][j] > 40]
        if len(names) > 1: P = [Q(n) for n in names]; v['same'] = [[i + 1, j + 1, *(round(float(fit(P[i][w], P[j][w])), 2) for w in (1, 0))] for j in range(len(P)) for i in range(j)]; print(s, v['n'], 'first, second, letter, accent:', v['same'])
        for j in range(2, len(names) + 1):
            if all(l < .9 for a, b, l, _ in v.get('same', []) if b == j and a in punch): punch.append(j)
        v['punches'] = len(punch)
    k = [v['punches'] for v in V.values()]; print(len(k), 'accented letters,', sum(n > 1 for n in k), 'cut more than once,', sum(n > 2 for n in k), 'three times,', sum(k), 'punches')
    json.dump(V, open('research/greek_versions.json', 'w'), indent=0)


def dots(a):
    p, V = a; m, ink, lab = load('si', p); k = 1000 / m['scale']; out = []
    for i in V:
        x0, y0 = max(int(i['x']) - 6, 0), max(int(i['y']) - 14, 0); s = np.s_[y0:int(i['base']) + 8, x0:int(i['right']) + 12]; c = []
        for j in i['ids']: q = ink[s] * cv2.dilate((lab[s] == j).astype(np.float32), np.ones((3, 3))); yy, xx = np.nonzero(q); w = q[yy, xx]; c.append((np.average(xx, weights=w), np.average(yy, weights=w)) if w.sum() > 5 else None)
        if len(c) == 2 and None not in c: c.sort(key=lambda t: t[1]); out.append(((c[0][0] - c[1][0]) * k, (c[1][1] - c[0][1]) * k))
    return out


def control():
    by = defaultdict(list); [by[i['page']].append(i) for i in pickle.load(open('work/inst.pkl', 'rb')) if i['sort'] == 'i' and i['page'] % 12 == 0]
    with ProcessPoolExecutor(4) as ex: A = np.array([t for r in ex.map(dots, sorted(by.items())) for t in r])
    A = A[np.hypot(*(A - np.median(A, 0)).T) < 120]; np.save('work/control_off.npy', A); f = mixture(A[np.random.default_rng(0).choice(len(A), 2500, replace=False)], 1); r = dict(n=len(A), at=f[1][0].round(1).tolist(), spread=round(float(f[2]), 1)); json.dump(r, open('research/greek_control.json', 'w')); print(r)


if __name__ == '__main__':
    if sys.argv[1] == 'control': control()
    if sys.argv[1] == 'compare': compare()
    if sys.argv[1] == 'label': label()
    if sys.argv[1] == 'more': more()
    if sys.argv[1] == 'find':
        pages = [p for p in range(37, 587) if usable('si', p)]
        with ProcessPoolExecutor(4) as ex: r = [x for x in ex.map(one, pages, chunksize=4) if x[0]]
        F = np.array([f for a, _ in r for f in a], np.float32); R_ = np.array([q for _, b in r for q in b], float); np.savez('work/greek.npz', F=(np.clip(F, 0, 1.25) * 200).astype(np.uint8), R=R_); print(len(F), 'marks on', len(r), 'pages')
