"""Recover the metal: exact baselines, then the cast width and side bearings of every sort.

Inside a word, sorts stand body against body. So the distance between the reference points of two neighbours is
    x[i+1] - x[i] = right(c_i) + left(c_{i+1})
with left/right fixed per sort. Thousands of neighbours give a heavily over-determined robust linear system.
One constant cannot be observed (moving all faces inside their bodies by the same amount), see `gauge`.
"""
import pickle, json, numpy as np
from collections import defaultdict, Counter
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import lsqr
from blobs import PITCH
U = 1000 / PITCH


def load():
    I = [i for i in pickle.load(open('work/reg.pkl', 'rb')) if i.get('q', 0) > .90]
    for i in I:
        k = i['s'] / PITCH; i['X'] = i['x'] + i['dx'] * k; i['Y'] = i['base'] + i['dy'] * k      # template origin in page pixels
    return I


def baselines(I, it=6):
    """Alternate: per-line smooth baseline <-> per-sort vertical offset. Returns offsets (pt84) and residuals."""
    off = defaultdict(float); L = defaultdict(list)
    for i in I: L[(i['page'], i['line'])].append(i)
    for _ in range(it):
        for ln, v in L.items():
            k = v[0]['s'] / PITCH; x = np.array([i['X'] for i in v]); y = np.array([i['Y'] / 1 - off[i['sort']] * k for i in v])
            if len(v) < 6:
                b = np.median(y)
                for i in v: i['by'] = b
                continue
            x0, sx = x.mean(), max(np.ptp(x) / 2, 1); u = (x - x0) / sx; ok = np.ones(len(v), bool)
            for _k in range(6):
                c = np.polyfit(u[ok], y[ok], 3 if ok.sum() > 24 else 1); r = y - np.polyval(c, u); ok = np.abs(r) < max(2.5 * 1.4826 * np.median(np.abs(r[ok])), .4)
                if ok.sum() < 6: ok[:] = True; break
            b = np.polyval(c, u)
            for i, bb in zip(v, b): i['by'] = bb
        by = defaultdict(list)
        for i in I: by[i['sort']].append((i['Y'] - i['by']) / (i['s'] / PITCH))
        off = defaultdict(float, {c: float(np.median(v)) for c, v in by.items()})
        g = off['n']; off = defaultdict(float, {c: o - g for c, o in off.items()})
    res = {c: float(1.4826 * np.median(np.abs(np.array(v) - np.median(v)))) for c, v in by.items()}
    return off, res


def pairs(I, maxgap=11.):
    """Neighbours inside a word: (sort a, sort b, distance pt84, gap between ink edges)."""
    L = defaultdict(list); P = []
    allI = pickle.load(open('work/inst.pkl', 'rb')); reg = {(i['page'], i['ids'][0]): i for i in I}
    for i in allI: L[(i['page'], i['line'])].append(i)
    for ln, v in L.items():
        v.sort(key=lambda i: i['x'])
        for a, b in zip(v[:-1], v[1:]):
            A = reg.get((a['page'], a['ids'][0])); B = reg.get((b['page'], b['ids'][0]))
            if A is None or B is None: continue
            k = PITCH / A['s']; P.append((A['sort'], B['sort'], (B['X'] - A['X']) * k, (b['x'] - a['right']) * k, a['page'], a['line']))
    return P


def solve(P, sorts, prior=None, it=12, reg=1e-3):
    ix = {c: n for n, c in enumerate(sorts)}; n = len(sorts)
    A = np.array([ix[p[0]] for p in P]); B = np.array([ix[p[1]] for p in P]); d = np.array([p[2] for p in P]); w = np.ones(len(P)); m = len(P)
    x = np.zeros(2 * n)
    for _ in range(it):
        s = np.sqrt(w); r = np.concatenate([np.arange(m), np.arange(m), m + np.arange(2 * n)]); c = np.concatenate([A, n + B, np.arange(2 * n)])
        M = coo_matrix((np.concatenate([s, s, np.full(2 * n, reg)]), (r, c)), (m + 2 * n, 2 * n)).tocsr()
        x = lsqr(M, np.concatenate([d * s, reg * x]), x0=x, atol=1e-10, btol=1e-10, iter_lim=4000)[0]
        e = d - x[A] - x[n + B]; sig = max(1.4826 * np.median(np.abs(e)), .15); w = 1 / np.maximum(1, np.abs(e) / (1.2 * sig)) * (np.abs(e) < 6 * sig)
    return x[:n], x[n:], e, sig


def ink_edges():
    """Horizontal extent of the 50 % contour of every averaged sort, in pt84 relative to its template origin."""
    import glob, register as R; from average import AOS, ALEAD
    out = {}
    for f in glob.glob('work/avg/*.npz'):
        z = np.load(f); m = z['med'] > .5; u = np.where(m.sum(0) > 1)[0]; v = np.where(m.sum(1) > 1)[0]
        if len(u): out[str(z['sort'])] = ((u[0] / AOS) - ALEAD, ((u[-1] + 1) / AOS) - ALEAD, R.UP - v[0] / AOS, R.UP - (v[-1] + 1) / AOS)
    return out


def heads():
    """Same system for the running heads. Numerals are set solid; capitals carry one constant thin space between all letters."""
    I = [i for i in pickle.load(open('work/reg_top.pkl', 'rb')) if i.get('q', 0) > .85]; L = defaultdict(list); P = []
    for i in I: i['X'] = i['x'] / (i['s'] / PITCH) + i['dx']; L[i['page']].append(i)
    for p, v in L.items():
        v.sort(key=lambda i: i['X']); P += [(a['sort'], b['sort'], b['X'] - a['X'], (b['x'] - a['right']) * PITCH / a['s']) for a, b in zip(v[:-1], v[1:]) if (a['sort'][0] == '#') == (b['sort'][0] == '#')]
    # vertical position: median foot of the letters of a line is the baseline
    off = {}; R = {}
    for p, v in L.items():
        cap = [i for i in v if i['sort'][0] != '#' and i['sort'][0] in 'AEHILMNPRT']
        if len(cap) >= 5:
            x = np.array([i['x'] for i in cap]); y = np.array([i['base'] + i['dy'] * i['s'] / PITCH for i in cap]); c = np.polyfit(x, y, 1) if np.ptp(x) > 300 else [0, np.median(y)]; R[p] = c
    by = defaultdict(list)
    for p, v in L.items():
        if p in R:
            for i in v: by[i['sort']].append((i['base'] + i['dy'] * i['s'] / PITCH - np.polyval(R[p], i['x'])) / (i['s'] / PITCH))
    return P, {c: (float(np.median(v)), float(1.4826 * np.median(np.abs(np.array(v) - np.median(v)))), len(v)) for c, v in by.items()}


SYM = 'o x l n u H I O M T V A'.split()                                     # letters whose two sides are alike

# never set next to another letter in the book, so the bearings are borrowed from sides of the same shape (left like, right like)
BORROW = {'k': ('h', 'x'), 'K': ('H', 'R'), 'X': ('A', 'A'), 'Y': ('V', 'V'), 'Z': ('E', 'E')}


def report(sorts=None):
    I = load(); off, res = baselines(I); P = pairs(I); E = ink_edges(); cnt = Counter()
    Q = [p for p in P if p[3] < 9]
    for p in Q: cnt['L' + p[1]] += 1; cnt['R' + p[0]] += 1
    good = sorted(c for c in E if not c.startswith('#') and not c.endswith('.sc') and c not in BORROW and cnt['L' + c] + cnt['R' + c] >= 4)
    G = set(good); Q = [p for p in Q if p[0] in G and p[1] in G]; a, b, e, sig = solve(Q, good); ix = {c: i for i, c in enumerate(good)}
    per = defaultdict(list)
    for p, r in zip(Q, e): per['R' + p[0]].append(r); per['L' + p[1]].append(r)
    # a: origin -> right body edge, b: left body edge -> origin
    M = {}
    for c in good:
        l, r, t, d = E[c]; n = min(cnt['L' + c], cnt['R' + c])
        M[c] = dict(left=b[ix[c]], right=a[ix[c]], lsb=b[ix[c]] + l, rsb=a[ix[c]] - r, nL=cnt['L' + c], nR=cnt['R' + c], base=off.get(c, 0.), base_sd=res.get(c, 0.))
    g = np.median([(M[c]['rsb'] - M[c]['lsb']) / 2 for c in SYM])
    for m in M.values(): m['left'] += g; m['lsb'] += g; m['right'] -= g; m['rsb'] -= g
    return M, E, P, Q, e, sig, off, res, g
