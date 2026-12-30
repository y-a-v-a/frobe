"""From the average print back towards the punch.

OG draws the edge of the average print. This module asks a different question: what is the simplest shape that, inked, pressed into damp paper,
scanned and averaged, gives that edge?

1. unprint()   the printed edge is treated as a shape blurred by ROUND units; the blur is undone, with as few bends as the evidence allows
               (total variation of the tangent). Nobody tells it where the corners are: they appear, or they do not.
2. corners()   places where the direction turns on a few units, while it hardly turns next to them
3. some ink is taken off: 5 units on either side of a stem, less from thinner strokes, as in the leanest tenth of the prints
4. between two corners: a straight line if that is within LINE units, otherwise the fewest curves; the corners are where these meet
"""
import hashlib, os, numpy as np, scipy.sparse as sp
from scipy.sparse.linalg import splu
from numba import njit
from outline import resample, smooth, area, fit_seg, dp

ROUND, INK, STEM, LINE = 12., 5., 90., 3.       # INK is what a stroke of STEM units loses on either side; thinner strokes lose less, in proportion

# What the eye decided, one letter at a time, with the pictures of look.py. Positions are font units.
#   rings   the inside is a small ring that the rules read as a polygon
#   round   no corner here: noise of a rare sort
#   line    this edge is one straight line
#   bend    this edge has no straight part
# Names are those of the files in work/avg.
#   ink     a thin join that failed in print: let the ink run together here
#   calm    follow the wavers of a rare sort this many times less closely
#   sharp   a corner here, though the print is too round for the rules: the same serif has one on every letter around it
HAND = {
    '#8': dict(rings=True), '#9': dict(rings=True), '#9_2': dict(rings=True), '#6': dict(rings=True, round=[(340, 122)]), '#0': dict(rings=True),
    'q_tilde': dict(ink=[(350, 36)]), 'at': dict(ink=[(600, 120, .8), (588, 60, .8)]), 'Q_z': dict(round=[(764, 395)], calm=3.),
    'O': dict(bend=[(560, 80)]), 'Q': dict(bend=[(600, 90)]), 'H': dict(line=[(350, 385)]), 'g': dict(rings=True), 'm': dict(sharp=[(30, 14), (29, 46)]), 'p': dict(round=[(217, -257)]), 'thorn': dict(round=[(217, -257)]), 'que': dict(round=[(298, -252), (528, -247)]), 'S': dict(round=[(440, 212)]), 'B': dict(round=[(194, 655)]), 'L': dict(round=[(227, 588)]), 'J.alt': dict(round=[(-48, -137)], calm=1.5),
}


@njit(cache=True, fastmath=True)
def field(P, A, B, s):
    """Ink at the points P when the shape with edges A->B (ink on the left) is blurred by s, and how it changes when an edge moves outwards.
    Sum over the edges of a vector field whose divergence is the Gaussian, so no pixels are involved."""
    M, N = len(P), len(A); f = np.zeros(M); q = 1 / (2 * s * s); c = 1 / (2 * np.pi); I = []; J = []; V = []
    for j in range(M):
        t = 0.
        for e in range(N):
            dx = .5 * (A[e, 0] + B[e, 0]) - P[j, 0]; dy = .5 * (A[e, 1] + B[e, 1]) - P[j, 1]; r = dx * dx + dy * dy
            if r < 1e-9: g = 0.; E = 1.
            elif r * q > 30: g = 1 / r; E = 0.
            else: E = np.exp(-r * q); g = (1 - E) / r
            t += (dx * (B[e, 1] - A[e, 1]) + dy * (A[e, 0] - B[e, 0])) * g * c
            if r * q < 7: I.append(j); J.append(e); V.append(E * c * 2 * q)
        f[j] = t
    return f, np.array(I), np.array(J), np.array(V)


def unprint(cs, sig=ROUND, mu=100., eps=.6, h=4., rounds=40):
    """Closed polylines (ink on the left) -> closed polylines, sharpened; and the remaining difference at the edge, in units."""
    T = [smooth(resample(c, 2.), 1.2) for c in cs]; P = np.vstack([resample(t, 3.) for t in T]); X = [resample(t, h) for t in T]; n = [len(x) for x in X]; N = sum(n); of = np.cumsum([0] + n)
    hh = np.concatenate([np.full(len(x), np.hypot(*np.diff(np.vstack([x, x[:1]]), axis=0).T).mean()) for x in X]); X = np.vstack(X); at = np.arange(N)
    nx = np.concatenate([o + (np.arange(k) + 1) % k for o, k in zip(of, n)]); pv = np.concatenate([o + (np.arange(k) - 1) % k for o, k in zip(of, n)])
    D = sp.csr_matrix((np.concatenate([-2 / hh, 1 / hh, 1 / hh]), (np.tile(at, 3), np.concatenate([at, nx, pv]))), (N, N)); S = sp.csr_matrix((np.full(2 * N, .5), (np.concatenate([at, nx]), np.tile(at, 2))), (N, N)).T   # an edge moves with both its ends
    slope = sig * (2 * np.pi) ** .5; wd = 3 / eps ** 2; damp = sp.identity(2 * N) * (.02 * wd)
    for i in range(rounds):
        A, B = X, X[nx]; f, I, J, V = field(P, A, B, sig); r = (f - .5) * slope; G = sp.csr_matrix((V * slope, (I, J)), (len(P), N))
        E = sp.hstack([G @ sp.diags(B[:, 1] - A[:, 1]) @ S, G @ sp.diags(A[:, 0] - B[:, 0]) @ S]).tocsr()
        d = D @ X; w = mu / np.sqrt((d ** 2).sum(1) + (.02 if i > 8 else .1) ** 2); K = D.T @ sp.diags(w) @ D
        g = wd * (E.T @ r) + np.concatenate([K @ X[:, 0], K @ X[:, 1]]); s = -splu((wd * (E.T @ E) + sp.block_diag([K, K]) + damp).tocsc()).solve(g); s = np.stack([s[:N], s[N:]], 1); m = np.hypot(*s.T).max(); X = X + s * min(1, 4 / m)
        if m < .06: break
    f, *_ = field(P, X, X[nx], sig)
    return [X[a:b] for a, b in zip(of[:-1], of[1:])], (f - .5) * slope


# ---- reading corners off the sharpened outline ----
def turning(X):
    d = np.roll(X, -1, 0) - X; a = np.arctan2(d[:, 1], d[:, 0]); return (a - np.roll(a, 1) + np.pi) % (2 * np.pi) - np.pi, np.hypot(*d.T)


def corners(X, need=24., near=9., wide=24., hand=None, crisp=False):
    """Corners as (start, middle, end) along the outline. A corner turns at least `need` degrees more within +-near units than its surroundings do."""
    t, l = turning(X); t = np.degrees(t); s = np.concatenate([[0], np.cumsum(l)]); L = s[-1]; s = s[:-1]; n = len(X)
    gap = np.abs((s[:, None] - s[None] + L / 2) % L - L / 2); win = gap <= near; out = gap <= wide; w = win @ t; rest = (out @ t - w) * (2 * near) / (2 * wide - 2 * near)
    same = np.where(np.sign(rest) == np.sign(w), np.minimum(np.abs(rest), np.abs(w)), 0.); score = np.abs(w) - same; found = []
    if crisp: score *= (np.abs(t) >= np.maximum(np.abs(np.roll(t, 1)), np.abs(np.roll(t, -1)))) & (np.abs(t) > need * .4)     # the corners are already sharp: each is at one point
    for i in np.argsort(-score):
        if score[i] < need: break
        if any(gap[i, j] < 13 for j in found) or any(np.hypot(*(X[i] - q)) < 25 for q in (hand or {}).get('round', ())): continue
        found.append(i)
    for q in (hand or {}).get('sharp', ()):
        i = int(np.argmin(np.hypot(*(X - q).T)))
        if np.hypot(*(X[i] - q)) < 25 and not any(gap[i, j] < 13 for j in found): found.append(i)
    res = []
    for i in found:                                                         # the corner takes in neighbors as long as they turn the same way and sharply: more than 1 degree per unit
        lo = hi = i; g = np.sign(w[i])
        while g * t[(lo - 1) % n] > 4.2 and gap[i, (lo - 1) % n] < 17 and lo > i - n // 3: lo -= 1
        while g * t[(hi + 1) % n] > 4.2 and gap[i, (hi + 1) % n] < 17 and hi < i + n // 3: hi += 1
        k = np.arange(lo, hi + 1); m = float((k * np.abs(t[k % n])).sum() / max(np.abs(t[k % n]).sum(), 1e-9)); u = s_at(s, L, m, n); u0 = u % L - u; res.append((s_at(s, L, lo, n) - 3. + u0, u + u0, s_at(s, L, hi, n) + 3. + u0, float(t[k % n].sum())))
    return sorted(res, key=lambda c: c[1]), L


def s_at(s, L, i, n):
    k = int(np.floor(i)); f = i - k; a = s[k % n] + (k // n) * L; b = s[(k + 1) % n] + ((k + 1) // n) * L; return a + f * (b - a)


def walk(X, a, b, step=1.5):
    """Points along the closed outline from arc length a to b."""
    Q = np.vstack([X, X[:1]]); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); L = s[-1]; t = np.linspace(a, b, max(int(round((b - a) / step)), 3) + 1) % L
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1)


# ---- edges: straight where they can be, curved where they must ----
def ease(P, sigma):
    """Gaussian along an open line; the ends are mirrored through themselves, so they stay where they are."""
    n = len(P); k = min(n - 1, int(4 * sigma)); g = np.exp(-.5 * (np.arange(-k, k + 1) / sigma) ** 2); g /= g.sum()
    E = np.vstack([2 * P[0] - P[k:0:-1], P, 2 * P[-1] - P[-2:-k - 2:-1]]); return np.stack([np.convolve(E[:, i], g, 'valid') for i in (0, 1)], 1)


def straight(P):
    """Best line through P: point, direction, largest distance."""
    m = P.mean(0); _, _, v = np.linalg.svd(P - m, full_matrices=False); d = v[0] * np.sign(v[0] @ (P[-1] - P[0]) or 1); r = (P - m) @ np.array([-d[1], d[0]]); return m + np.array([-d[1], d[0]]) * (r.max() + r.min()) / 2, d, np.ptp(r) / 2


def upright(m, d, P, tol):
    """A line that is all but level or upright becomes exactly that."""
    for ax in (0, 1):
        if np.ptp(P[:, ax]) <= tol and abs(d[ax]) < .03: c = np.zeros(2); c[1 - ax] = np.sign(d[1 - ax]); q = m.copy(); q[ax] = (P[:, ax].max() + P[:, ax].min()) / 2; return q, c
    return m, d


def longest(P, tol, least):
    """The longest straight stretch of P: (i, j) or None."""
    n = len(P); best = None; step = np.hypot(*(P[1] - P[0])); k = int(least / max(step, 1e-6))
    for i in range(0, n - k, 3):
        lo, hi = i + k, n - 1
        if straight(P[i:lo + 1])[2] > tol: continue
        while lo < hi:
            q = (lo + hi + 1) // 2
            if straight(P[i:q + 1])[2] <= tol: lo = q
            else: hi = q - 1
        if best is None or lo - i > best[1] - best[0]: best = (i, lo)
    return best


class Edge:
    """What lies between two corners: P the points it was read from."""
    def __init__(e, P, line, least, sure=False):
        L = np.hypot(*np.diff(P, axis=0).T).sum(); e.P = P; tol = min(max(line, min(.013 * L, 5.)), .6 + .035 * L); e.parts = []; e.rest = (0, 0)
        m, d, r = straight(P)
        if r <= tol or sure: e.parts = [('line', *upright(m, d, P, max(line, r)))]; return
        S = ease(P, 3.); hit = None if sure is None else longest(P, line, least)
        if hit and min(abs(straight(P[hit[0]:hit[1] + 1])[1])) > .14: hit = longest(P, line * .6, least * 1.3)      # stems and bars are straight; a stretch of a leg or a bowl has to prove it
        if hit and hit[0] > 10 and hit[1] < len(P) - 11:                      # in the middle of a curve that bends the same way before and after, only a long flat counts: a round back stays round
            i, j = hit; m, d, _ = straight(P[i:j + 1]); n_ = np.array([-d[1], d[0]]); a, b = (P[max(i - 20, 0)] - m) @ n_, (P[min(j + 20, len(P) - 1)] - m) @ n_
            if a * b > 0 and np.hypot(*(P[j] - P[i])) < 1.6 * least and max(abs(a), abs(b)) < 26: hit = None
        if hit and L > least * 1.15:
            i, j = hit; m, d, _ = straight(P[i:j + 1]); far = lambda k: abs((P[k] - m) @ np.array([-d[1], d[0]])) > 2.2 * line; e.rest = (i if 2 < i <= 14 and far(0) else 0, j if 2 < len(P) - 1 - j <= 14 and far(-1) else 0); m, d = upright(m, d, P[i:j + 1], line); cut = lambda k: m + d * ((P[k] - m) @ d); n = len(P)
            a, b = i + 6 if i > 10 else 0, j - 6 if j < n - 11 else n - 1                                   # leave the ends of the stretch to the curves beside it
            def lean(Q, to):                                                  # the curve comes from the ink, the line lies up to `line` beside it: lead one into the other over 60 units
                s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q[::-1], axis=0).T))])[::-1]; w = np.clip(1 - s / 60, 0, 1); return Q + (to - Q[-1]) * (w * w * (3 - 2 * w))[:, None]
            if i > 10: e.parts.append(('curve', lean(np.vstack([S[:a], [S[a]]]), cut(a)), None, d))
            e.parts.append(('line', m, d, cut(a), cut(b)))
            if j < n - 11: e.parts.append(('curve', lean(S[b:][::-1], cut(b))[::-1], d, None))
        else: e.parts = [('curve', S, None, None)]
    def end(e, first):
        """Point and direction (along the outline) at one end."""
        k = e.parts[0 if first else -1]
        if k[0] == 'line': return k[1], k[2]
        Q = k[1]; q = Q[:7] if first else Q[-7:]; m, d, _ = straight(q); return (Q[0] if first else Q[-1]), d


def meet(a, b, X, way, ink, reach=(9., 16.)):
    """Where two edges cross when they are carried on. X: the corner of the sharpened print, `way`: the direction there. When the edges would cross far
    beyond X, no metal ever printed there: the tip is cut blunt, and there are two corners."""
    (p, d), (q, e) = a, b; det = d[0] * e[1] - d[1] * e[0]; n1, n2 = np.array([-d[1], d[0]]), np.array([-e[1], e[0]]); nw = np.array([-way[1], way[0]])
    flat_tip = X + ink * nw; back = d @ e < 0                                 # back: the outline all but returns on itself
    if abs(det) > .2 or (back and abs(det) > .02):
        t = np.linalg.solve(np.stack([d, -e], 1), q - p); c = p + d * t[0]; full = c - ink * (n1 + n2) / max(1 + n1 @ n2, .1)      # the corner before the ink was taken off
        if np.hypot(*(full - X)) <= reach[0 if det > 0 and d @ e < -.35 else 1]: return [c]                                       # only a tip sharper than 70 degrees is that strict
        r = []
        for o, g in ((p, d), (q, e)):
            k = np.stack([g, -way], 1); k = g * np.linalg.solve(k, flat_tip - o)[0] if abs(np.linalg.det(k)) > .25 else None
            if k is None: return [flat_tip]
            r.append(o + k)
        w = (r[1] - r[0]) @ way; return r if w > 8 else [(r[0] + r[1]) / 2] if w > -4 else [c] if np.hypot(*(c - flat_tip)) < 25 else [flat_tip]
    return [flat_tip]


def curve(Q, t0, t1, tol, lam):
    """Points of an open curve -> cubic segments [(P0, C1, C2, P3)], smooth inside; nodes stand where the curve is level or upright."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); keep = np.concatenate([[True], np.diff(s) > .01]); s, Q = s[keep], Q[keep]
    if s[-1] < 8: a, b = Q[0], Q[-1]; return [(a, a + (b - a) / 3, b - (b - a) / 3, b)]
    n = max(int(round(s[-1] / 2.)), 6); u = np.linspace(0, s[-1], n + 1); P = np.stack([np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], 1); P = ease(P, min(3., n / 12))
    T = np.gradient(ease(P, min(3., n / 14)), axis=0); T /= np.maximum(np.hypot(*T.T), 1e-9)[:, None]
    if t0 is not None: T[0] = t0
    if t1 is not None: T[-1] = t1
    must = {0, n}; lead = max(int(18 / 2), 3)
    for ax in (0, 1):
        z = T[:, ax]
        for i in range(lead, n - lead):
            if z[i] == 0 or z[i] * z[i + 1] < 0:
                if min(abs(P[i, ax] - P[0, ax]), abs(P[i, ax] - P[n, ax])) < 3.: continue                     # hardly bends beyond its end: no node for that
                q = T[i].copy(); q[ax] = 0
                if np.hypot(*q) > .3: T[i] = q / np.hypot(*q); must.add(i)
    keep = [0]
    for i in sorted(must)[1:]:
        if i - keep[-1] > 6: keep.append(i)
        elif i == n: keep[-1] = n if len(keep) > 1 else keep[-1]; keep = keep if keep[-1] == n else keep + [n]
    F = set(keep); lo, hi = 14 if t0 is not None else 8, n - (14 if t1 is not None else 8); c = [i for i in range(n + 1) if i in F or (i % 2 == 0 and lo < i < hi and all(abs(i - f) > 14 for f in F))]; R = np.vstack([P, P[-1:] + 1e3])
    _, prev = dp(R, np.vstack([T, T[-1:]]), np.array(c), np.array([i in F for i in c]), tol, lam, 400); k = len(c) - 1; seq = [k]
    while k > 0: k = prev[k]; seq.append(k)
    seq = seq[::-1]; o = np.zeros(4); res = []
    for a, b in zip(seq[:-1], seq[1:]): i, j = c[a], c[b]; fit_seg(R, i, j, *T[i], *(-T[j]), o); res.append((P[i], np.array(o[:2]), np.array(o[2:]), P[j]))
    return res


@njit(cache=True)
def through(P, N, A, B):
    """From each point along N (into the ink): how far to the other side?"""
    out = np.full(len(P), 1e9)
    for i in range(len(P)):
        for e in range(len(A)):
            ax, ay = A[e, 0] - P[i, 0], A[e, 1] - P[i, 1]; ex, ey = B[e, 0] - A[e, 0], B[e, 1] - A[e, 1]; det = ex * N[i, 1] - ey * N[i, 0]
            if abs(det) < 1e-9: continue
            t = (ex * ay - ey * ax) / det; u = (N[i, 0] * ay - N[i, 1] * ax) / det
            if t > 6. and 0. <= u < 1. and t < out[i]: out[i] = t
    return out


def weight(P, N, A, B, k=1.):
    """How thick is the stroke at each point of an edge, as a part of STEM and at most 1; evened out along the edge."""
    w = np.minimum(through(P, N, A, B) / k, STEM); m = len(w); g = min(8., m / 6); x = np.arange(-m, m + 1); return np.convolve(np.pad(w, m, mode='edge'), np.exp(-.5 * (x / g) ** 2) / np.exp(-.5 * (x / g) ** 2).sum(), 'same')[m:-m] / STEM


def past(Q, c, d, near=26.):
    """Q without the first points that lie before the corner c, seen along d."""
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); k = np.where((s < min(near, s[-1] * .6)) & ((Q - c) @ d < 2.5))[0]; return Q[k[-1] + 1:] if len(k) else Q


def draw(X, ink=None, line=LINE, least=120., tol=3., lam=1.2, info=None, hand=None, need=24., crisp=False):
    """One sharpened outline -> nodes (P0, C1, C2, corner?, straight?) of segments that start at P0. ink(P, normals): how much to take off at each point."""
    cr, L = corners(X, need, hand=hand, crisp=crisp) if not (hand or {}).get('rings') or area(X) > 0 else ([], np.hypot(*np.diff(np.vstack([X, X[:1]]), axis=0).T).sum())
    if info is not None: info += [(tuple(walk(X, c[1], c[1] + 1)[0]), c[3]) for c in cr]
    def inward(P):
        t = np.gradient(P, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]; n = np.stack([-t[:, 1], t[:, 0]], 1); return P + (0. if ink is None else ink(P, n)[:, None]) * n
    if not cr:                                                               # a ring: start where it is lowest
        P = walk(X, 0, L); s0 = L * np.argmin(P[:, 1]) / (len(P) - 1); W = walk(X, s0 - 40, s0 + L + 40); W = ease(inward(ease(W, 3.)), 3.); k = int(round(40 / (L + 80) * (len(W) - 1))); Q = W[k:-k].copy(); Q[-1] = Q[0]; h = np.array([1., 0]) * np.sign(Q[2, 0] - Q[0, 0]); parts = [curve(Q, h, h, tol, lam)]
        return [(*map(tuple, q[:3]), False, False) for q in parts[0]]
    def read(cr):
        m = len(cr); edges = []; more = []
        for i, c in enumerate(cr):
            d = cr[(i + 1) % m]; a, b = c[2], d[0] + (L if i == m - 1 else 0)
            if b - a < 8: q = (a + b) / 2; a, b = q - 4, q + 4
            P = walk(X, a - 6, b + 6); E = ease(P, 2.); near = lambda k: any(np.hypot(*(E - q).T).min() < 25 for q in (hand or {}).get(k, ())); I = inward(E); e = Edge(I[4:-4], line, least, near('line') or (None if near('bend') else False)); e.ink = np.hypot(*(I[4] - E[4])), np.hypot(*(I[-5] - E[-5])); edges.append(e); step = (b - a + 12) / (len(P) - 1)
            for k, r in ((e.rest[0], -1), (e.rest[1], 1)):                    # a line that covers all but the last few units, and there turns away: two corners stood close together
                n = d if r > 0 else c                                         # the corner next to it; an inner corner is just reached by the line
                if k and n[3] > 0: s = a - 6 + (4 + k) * step; more.append((s - 2., s, s + 2., 30.))
        return edges, more
    edges, more = read(cr)
    if more: cr = sorted([(c[0] - L * (c[1] >= L), c[1] % L, c[2] - L * (c[1] >= L), c[3]) for c in cr + more], key=lambda c: c[1]); edges, _ = read(cr)
    m = len(cr)
    at = []
    for i, c in enumerate(cr):
        v = walk(X, c[1] - 5, c[1] + 5); way = v[-1] - v[0]; at.append(meet(edges[i - 1].end(False), edges[i].end(True), walk(X, c[1], c[1] + 1)[0], way / np.hypot(*way), (edges[i - 1].ink[1] + edges[i].ink[0]) / 2))
    out = []; side = lambda a, b, k: (tuple(a), tuple(a + (b - a) / 3), tuple(b - (b - a) / 3), k, True)
    for i, e in enumerate(edges):
        p, q = at[i][-1], at[(i + 1) % m][0]
        if len(at[i]) > 1: out.append(side(at[i][0], p, True))
        first = len(out)
        for k, part in enumerate(e.parts):
            a = p if k == 0 else None; b = q if k == len(e.parts) - 1 else None
            if part[0] == 'line': out.append(side(part[3] if a is None else a, part[4] if b is None else b, False))
            else:
                Q = part[1]
                if a is not None: Q = np.vstack([[a], past(Q, a, e.end(True)[1])])
                if b is not None: Q = np.vstack([past(Q[::-1], b, -e.end(False)[1])[::-1], [b]])
                out += [(tuple(z[0]), tuple(z[1]), tuple(z[2]), False, False) for z in curve(Q, part[2], part[3], tol, lam)]
        out[first] = (*out[first][:3], True, out[first][4])
    return out


def flat(nodes, k=10):
    """Nodes -> polyline."""
    out = []; t = np.linspace(0, 1, k + 1)[:-1, None]
    for a, b in zip(nodes, nodes[1:] + nodes[:1]):
        p, c, d, q = map(np.array, (a[0], a[1], a[2], b[0]))
        if a[4]: out.append(p[None]); continue
        out.append((1 - t) ** 3 * p + 3 * (1 - t) ** 2 * t * c + 3 * (1 - t) * t * t * d + t ** 3 * q)
    return np.vstack(out)


def swell(F, d):
    """Polylines with corners, grown by d; corners stay corners, and edges too short to last disappear."""
    import pyclipper
    o = pyclipper.PyclipperOffset(2.2); o.AddPaths([np.round(x * 256).astype(int).tolist() for x in F], pyclipper.JT_MITER, pyclipper.ET_CLOSEDPOLYGON); return [np.array(p, float) / 256 for p in o.Execute(d * 256)]


def outline(cs, dx=0., dy=0., thin=0., n=360, k=1., name=None, lean=0.):
    """Contours of an averaged print -> what the metal may have looked like, as nodes, moved by dx, dy; and how far a print of it would be from the average.
    thin: extra ink to take off (or, below zero, to give back). k: the image was scaled by k, and its rounding with it.
    lean: ink to take off as well, in proportion to the stroke."""
    if sum(area(c) for c in cs) < 0: cs = [c[::-1] for c in cs]
    if k != 1:                                                               # a scaled piece: sharpen it at full size, then give back the weight it lost, then scale
        N, off = outline([c / k for c in cs], 0, 0, 0, n); X = sorted(swell([flat(q) for q in N], INK - (INK + thin) / k), key=lambda x: -abs(area(x))); m = lambda q: (q[0] * k + dx, q[1] * k + dy)
        return [[(m(a), m(b), m(c), *w) for a, b, c, *w in draw(resample(x, 2.), tol=4., crisp=True)] for x in X if abs(area(x)) > 400], off * k
    cs = sorted(cs, key=lambda c: -abs(area(c))); e = max(9.5 / n ** .5, .7) / .7; sig = ROUND * k; key = hashlib.sha1(b''.join(np.round(c, 2).tobytes() for c in cs) + f'{sig} {e:.3f} 1'.encode()).hexdigest()[:20]; f = f'work/unprint/{key}.npz'
    if os.path.exists(f): z = np.load(f); X = [z[f'arr_{i}'] for i in range(len(z.files))]
    else: X, _ = unprint(cs, sig, eps=.6 * e); os.makedirs('work/unprint', exist_ok=True); np.savez(f, *X)
    hand = {a: b if a in ('rings', 'calm') else [np.array(q[:2]) - (dx, dy) for q in b] for a, b in HAND.get(name, {}).items()}; loose = max(1., e / 1.9) ** .4; rule = dict(hand=hand, need=24. * loose, line=LINE * loose, tol=3. * loose * hand.get('calm', 1.))       # a rare sort is known less well, so it takes more to call something a corner and less to call it a line
    F = [flat(draw(x, **rule)) for x in X]; A = [resample(x, 3.) for x in F]; P = np.vstack([resample(smooth(resample(c, 2.), 1.2), 3.) for c in cs])
    off = (field(P, np.vstack(A), np.vstack([np.roll(a, -1, 0) for a in A]), sig)[0] - .5) * sig * (2 * np.pi) ** .5
    a = np.vstack(X); b = np.vstack([np.roll(x, -1, 0) for x in X])
    ink = lambda P, N: np.maximum((INK + lean) * weight(P, N, a, b, k), .3 * INK) + thin
    move = lambda q: (q[0] + dx, q[1] + dy); return [[(move(a), move(b), move(c), *w) for a, b, c, *w in draw(x, ink, **rule)] for x in X], float(np.sqrt((off ** 2).mean()))
