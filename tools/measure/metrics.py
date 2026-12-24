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
    for v in L.values():                                                    # heading capitals stand on a higher line than the text: such lines say nothing about text sorts
        t = sum(not i['sort'].endswith('.sc') and i['sort'] not in ('colon', 'semicolon') for i in v) < 3
        for i in v: i['alone'] = t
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
        for i in I:
            if not i.get('alone'): by[i['sort']].append((i['Y'] - i['by']) / (i['s'] / PITCH))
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

# never or hardly ever set next to another letter in the book, so the bearings are borrowed from sides of the same shape (left like, right like)
BORROW = {'colon': ('period', 'period'), 'semicolon': ('comma', 'comma'), 'k': ('h', 'x'), 'K': ('H', 'R'), 'X': ('A', 'A'), 'Y': ('V', 'V'), 'Z': ('E', 'E')}


def report(sorts=None):
    I = load(); off, res = baselines(I); P = pairs(I); E = ink_edges(); cnt = Counter()
    Q = [p for p in P if p[3] < 9]
    for p in Q: cnt['L' + p[1]] += 1; cnt['R' + p[0]] += 1
    good = sorted(c for c in E if not c.startswith('#') and (not c.endswith('.sc') or c == 'R_rum.sc') and c not in BORROW and cnt['L' + c] + cnt['R' + c] >= 4)
    G = set(good); Q = [p for p in Q if p[0] in G and p[1] in G]; a, b, e, sig = solve(Q, good); ix = {c: i for i, c in enumerate(good)}
    per = defaultdict(list); cnt = Counter(['L' + p[1] for p in Q] + ['R' + p[0] for p in Q])
    for p, r in zip(Q, e): per['R' + p[0]].append(r); per['L' + p[1]].append(r)
    # a: origin -> right body edge, b: left body edge -> origin
    M = {}
    for c in good:
        l, r, t, d = E[c]; n = min(cnt['L' + c], cnt['R' + c])
        M[c] = dict(left=b[ix[c]], right=a[ix[c]], lsb=b[ix[c]] + l, rsb=a[ix[c]] - r, nL=cnt['L' + c], nR=cnt['R' + c], base=off.get(c, 0.), base_sd=res.get(c, 0.))
    g = np.median([(M[c]['rsb'] - M[c]['lsb']) / 2 for c in SYM])
    for m in M.values(): m['left'] += g; m['lsb'] += g; m['right'] -= g; m['rsb'] -= g
    return M, E, P, Q, e, sig, off, res, g


def left_foot(c):
    """Lowest ink in the left 40 % of a letter, pt84 above the template baseline (a k has a spur on the right that dips lower)."""
    import register as R; from average import AOS
    m = np.load(f'work/avg/{c}.npz')['med'] > .5; u = np.where(m.any(0))[0]; m = m[:, u[0]:u[0] + int(.4 * (u[-1] - u[0]))]; return R.UP - (np.where(m.sum(1) > 3)[0][-1] + 1) / AOS


def folio_base():
    """Digits of one folio share a baseline: alternate folio height <-> digit offset; the foot of the 1 defines zero."""
    I = [i for i in pickle.load(open('work/reg_top.pkl', 'rb')) if i.get('q', 0) > .85 and i['sort'][0] == '#']; L = defaultdict(list); off = defaultdict(float); E = ink_edges()
    for i in I: L[i['page']].append((i['sort'], (i['base'] + i['dy'] * i['s'] / PITCH) / (i['s'] / PITCH)))
    for _ in range(30):
        by = defaultdict(list)
        for v in L.values():
            if len(v) < 2: continue
            h = np.median([y - off[c] for c, y in v])
            for c, y in v: by[c].append(y - h)
        off = defaultdict(float, {c: float(np.median(v)) for c, v in by.items()})
    sd = {c: float(1.4826 * np.median(np.abs(np.array(v) - np.median(v)))) for c, v in by.items()}; z = off['#1'] - E['#1'][3] - .3
    return {c: o - z for c, o in off.items()}, sd


PRIOR = {('q_uod', 'R'): ('b', 'R'), ('v_er', 'L'): ('y', 'L'), ('parenleft', 'L'): ('d', 'L'), ('L', 'L'): ('I', 'L')}   # side seen fewer than 5 times inside a word


def finish():
    """Everything in font units (1000 per line pitch), written to research/metrics.json."""
    M, E, P, Q, e, sig, off, res, g = report(); far = [p for p in pairs(load(), 60) if p[0] in M and p[1] in M and p[3] < 45]
    for (c, s), (d, t) in PRIOR.items(): k = {'L': 'lsb', 'R': 'rsb'}; dv = M[d][k[t]] - M[c][k[s]]; M[c][k[s]] += dv; M[c][{'L': 'left', 'R': 'right'}[s]] += dv
    lo = set('abcdefghilmnopqrstuxyz'); x = np.array([(p[2] - M[p[0]]['right'] - M[p[1]]['left']) * U for p in far if p[0] in lo and p[1] in lo]); one = x[(x > 90) & (x < 215)]; two = x[(x > 215) & (x < 400)]
    space = float(np.median(one)); print('word space: median', round(space, 1), 'n', len(one), ' double', round(float(np.median(two)), 1), len(two)); S = space / U
    # sides with little evidence inside words: use neighbours across one or two spaces as well, folded back by the space
    new = {}
    for c in M:
        for s, n in (('L', 'nL'), ('R', 'nR')):
            if M[c][n] >= 40: continue
            v = [p[2] - (M[p[0]]['right'] if s == 'L' else M[p[1]]['left']) for p in far if p[1 if s == 'L' else 0] == c]
            if not v: continue
            q = M[c]['left' if s == 'L' else 'right']; r = np.array(v) - q; r = r - np.round(r / S) * S; r = r[np.abs(r) < 45 / U]
            if len(r) >= 3: new[(c, s)] = (float(np.median(r)), len(r))
    for (c, s), (d, n) in new.items():
        a, b = ('left', 'lsb') if s == 'L' else ('right', 'rsb'); M[c][a] += d; M[c][b] += d; M[c]['f' + s] = n
    d = M['ampersand']['right'] - (E['ampersand'][1] + 0); M['ampersand']['right'] -= d; M['ampersand']['rsb'] = 0.          # always followed by a space: see PROGRESS.md
    for c in ('hyphen', 'hyphen_2', 'hyphen_3', 'slash', 'slash_2'): M[c]['right'] = E[c][1] + M[c]['lsb']; M[c]['rsb'] = M[c]['lsb']                          # only ever at line ends
    w = M['dotlessi']; M['i~'].update(left=w['left'], lsb=w['left'] + E['i~'][0])
    for c, (l, r) in BORROW.items():
        a, b, o = M[l]['lsb'], M[r]['rsb'], E[c]; M[c] = dict(left=a - o[0], right=b + o[1], lsb=a, rsb=b, nL=0, nR=0, base=off.get(c, 0.), base_sd=res.get(c, 0.), borrowed=f'{l} {r}')
    # heading fount
    HP, hb = heads(); H = {}
    for kind in ('#', 'sc'):
        T = [p for p in HP if (p[0][0] == '#') == (kind == '#') and p[3] < 16]; so = sorted({p[0] for p in T} | {p[1] for p in T}); a, b, ee, s2 = solve(T, so); cn = Counter(p[0] for p in T); cl = Counter(p[1] for p in T)
        h = {c: dict(left=b[i], right=a[i], lsb=b[i] + E[c][0], rsb=a[i] - E[c][1], nL=cl[c], nR=cn[c]) for i, c in enumerate(so)}
        sym = ['#0', '#1', '#8'] if kind == '#' else [c + '.sc' for c in 'IHOTVAMN']; gg = np.median([(h[c]['rsb'] - h[c]['lsb']) / 2 for c in sym]); ls = 0
        for m in h.values(): m['left'] += gg; m['lsb'] += gg; m['right'] -= gg; m['rsb'] -= gg
        if kind == 'sc':
            ref = np.mean([M[c]['lsb'] + M[c]['rsb'] for c in 'IHEMNTVA']); ls = np.mean([h[c + '.sc']['lsb'] + h[c + '.sc']['rsb'] for c in 'IHEMNTVA']) - ref
            for m in h.values(): m['right'] -= ls / 2; m['rsb'] -= ls / 2; m['left'] -= ls / 2; m['lsb'] -= ls / 2
            H_ls = ls
        for c, m in h.items(): m['base'], m['base_sd'], _ = hb[c]; M[c] = m
        if kind == '#':
            b, sd = folio_base()
            for c in h: h[c]['base'], h[c]['base_sd'] = b[c], sd[c]
        print(kind, 'pairs', len(T), 'sigma', round(s2 * U, 1), 'letterspace', round(ls * U, 1))
    # title page lines are spaced far wider than the running heads, so their rare capitals borrow too
    for c, l, r in (('Q.sc', M['O.sc']['lsb'], .75 * M['Q']['rsb']), ('X.sc', M['A.sc']['lsb'], M['A.sc']['rsb']), ('F.sc', M['E.sc']['lsb'], .75 * M['F']['rsb'])):
        M[c].update(lsb=l, rsb=r, left=l - E[c][0], right=r + E[c][1], borrowed={'Q.sc': 'O.sc Q', 'X.sc': 'A.sc A.sc', 'F.sc': 'E.sc F'}[c])
    w = M['i']['left'] + M['i']['right']; M['dotlessi'].update(left=M['i']['lsb'] - E['dotlessi'][0], lsb=M['i']['lsb']); M['dotlessi']['right'] = w - M['dotlessi']['left']; M['dotlessi']['rsb'] = M['dotlessi']['right'] - E['dotlessi'][1]
    # sorts from margins and signature lines have no reliable baseline of their own: stand them on their feet
    for c, ref in (('K', 'H'), ('k', 'h'), ('X', 'H'), ('Y', 'H'), ('Z', 'E'), ('X.sc', 'H.sc'), ('F.sc', 'H.sc'), ('Q.sc', None)):
        if ref: M[c]['base'] = M[ref]['base'] + left_foot(c) - left_foot(ref); M[c]['feet'] = ref
        else: M[c]['base'] = 0.
    out = {}
    for c, m in sorted(M.items()): out[c] = {k: (round(float(v) * U, 1) if k in ('left', 'right', 'lsb', 'rsb', 'base', 'base_sd') else v) for k, v in m.items()}; out[c]['width'] = round((m['left'] + m['right']) * U, 1)
    pr = defaultdict(list)
    for p, r in zip(Q, e): pr[p[:2]].append(r * U)
    kern = sorted(((a, b, len(v), round(float(np.median(v)), 1)) for (a, b), v in pr.items() if len(v) >= 20), key=lambda t: -abs(t[3]))
    json.dump(dict(space=round(space, 1), letterspace=round(H_ls * U, 1), pairs=len(Q), pair_types=len(kern), median_abs=round(float(np.median([abs(k[3]) for k in kern])), 2), worst=kern[:25], sorts=out), open('research/metrics.json', 'w'), indent=1)
    return M, kern


if __name__ == '__main__':
    M, kern = finish(); print(len(kern), 'pair types, median |residual|', np.median([abs(k[3]) for k in kern])); print(kern[:40])
    for c, m in sorted(M.items()):
        if c[0] == '#' or c.endswith('.sc') or m['nL'] < 40 or m['nR'] < 40: print(f"{c:11s} lsb {m['lsb'] * U:6.1f} rsb {m['rsb'] * U:6.1f} w {(m['left'] + m['right']) * U:6.1f} n {m['nL']}/{m['nR']} base {m['base'] * U:5.1f}±{m['base_sd'] * U:.1f} {m.get('borrowed', '')}")
