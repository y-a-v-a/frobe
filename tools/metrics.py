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
