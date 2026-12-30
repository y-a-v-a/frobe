"""Density image -> clean cubic Bezier outlines.

1. iso-contour of the median impression at 50 % ink
2. arc-length resampling, tangents from a small Gaussian window
3. nodes forced at real horizontal/vertical extrema, the rest chosen by dynamic programming that trades node count
   against deviation, so curves are as simple as the evidence allows and never kinked
"""
import numpy as np
from numba import njit
from skimage import measure

STEP = 2.0        # units between samples along the contour


def contours(img, os, up, lead, upm_scale, level=.5, min_area=60):
    """img indexed [v,u]; returns closed polylines in font units (y up), outer ones counter-clockwise."""
    pad = np.pad(img, 2); out = []
    for c in measure.find_contours(pad, level):
        if len(c) < 12 or np.hypot(*(c[0] - c[-1])) > 1.5: continue
        v = c[:-1, 0] - 2; u = c[:-1, 1] - 2
        P = np.stack([((u + .5) / os - lead) * upm_scale, (up - (v + .5) / os) * upm_scale], 1)
        a = area(P)
        if abs(a) < min_area: continue
        out.append(P)
    return out


def area(P):
    x, y = P[:, 0], P[:, 1]; return .5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def resample(P, step=STEP):
    Q = np.vstack([P, P[:1]]); d = np.hypot(*np.diff(Q, axis=0).T); s = np.concatenate([[0], np.cumsum(d)])
    n = max(int(round(s[-1] / step)), 12); t = np.linspace(0, s[-1], n, endpoint=False)
    return np.stack([np.interp(t, s, Q[:, 0]), np.interp(t, s, Q[:, 1])], 1)


def smooth(P, sigma):
    """Circular Gaussian on position; sigma in samples. Shrinkage is compensated (Taubin pair)."""
    n = len(P); f = np.fft.fftfreq(n) * 2 * np.pi; g = np.exp(-.5 * (f * sigma) ** 2); g = g * (2 - g)
    return np.real(np.fft.ifft(np.fft.fft(P, axis=0) * g[:, None], axis=0))


def tangents(P, sigma):
    n = len(P); f = np.fft.fftfreq(n) * 2 * np.pi; g = np.exp(-.5 * (f * sigma) ** 2)
    D = np.real(np.fft.ifft(np.fft.fft(P, axis=0) * (1j * np.sin(f) * g)[:, None], axis=0))
    return D / np.maximum(np.hypot(D[:, 0], D[:, 1]), 1e-9)[:, None]


@njit(cache=True)
def fit_seg(P, i, j, t0x, t0y, t1x, t1y, out):
    """Least-squares cubic through samples i..j (circular) with fixed end tangents. Returns max squared deviation."""
    n = P.shape[0]; m = (j - i) % n
    if m == 0: m = n
    x0, y0 = P[i % n, 0], P[i % n, 1]; x3, y3 = P[j % n, 0], P[j % n, 1]
    u = np.zeros(m + 1); L = 0.
    for k in range(1, m + 1):
        a = (i + k - 1) % n; b = (i + k) % n
        L += np.sqrt((P[b, 0] - P[a, 0]) ** 2 + (P[b, 1] - P[a, 1]) ** 2); u[k] = L
    for k in range(m + 1): u[k] /= L
    al = be = L / 3.; ch = np.sqrt((x3 - x0) ** 2 + (y3 - y0) ** 2); err = 1e18
    for it in range(5):
        c00 = c01 = c11 = b0 = b1 = 0.
        for k in range(1, m):
            t = u[k]; s = 1 - t; B0 = s * s * s; B1 = 3 * s * s * t; B2 = 3 * s * t * t; B3 = t * t * t
            p = (i + k) % n; dx = P[p, 0] - (x0 * (B0 + B1) + x3 * (B2 + B3)); dy = P[p, 1] - (y0 * (B0 + B1) + y3 * (B2 + B3))
            ax, ay, bx, by = t0x * B1, t0y * B1, t1x * B2, t1y * B2
            c00 += ax * ax + ay * ay; c01 += ax * bx + ay * by; c11 += bx * bx + by * by; b0 += ax * dx + ay * dy; b1 += bx * dx + by * dy
        det = c00 * c11 - c01 * c01
        if det > 1e-9 * (c00 * c11 + 1e-12) and m > 2:
            al = (b0 * c11 - b1 * c01) / det; be = (c00 * b1 - c01 * b0) / det
        lo, hi = .05 * L, .85 * L
        al = min(max(al, lo), hi); be = min(max(be, lo), hi)
        x1, y1, x2, y2 = x0 + al * t0x, y0 + al * t0y, x3 + be * t1x, y3 + be * t1y
        err = 0.
        for k in range(1, m):
            t = u[k]; p = (i + k) % n
            for nr in range(2):
                s = 1 - t
                X = s * s * s * x0 + 3 * s * s * t * x1 + 3 * s * t * t * x2 + t * t * t * x3; Y = s * s * s * y0 + 3 * s * s * t * y1 + 3 * s * t * t * y2 + t * t * t * y3
                dX = 3 * s * s * (x1 - x0) + 6 * s * t * (x2 - x1) + 3 * t * t * (x3 - x2); dY = 3 * s * s * (y1 - y0) + 6 * s * t * (y2 - y1) + 3 * t * t * (y3 - y2)
                ex, ey = X - P[p, 0], Y - P[p, 1]; dd = dX * dX + dY * dY
                if nr == 0 and dd > 1e-9: t = min(max(t - (ex * dX + ey * dY) / dd, 0.), 1.)
            u[k] = t; e = ex * ex + ey * ey
            if e > err: err = e
    out[0] = x1; out[1] = y1; out[2] = x2; out[3] = y2
    return err


@njit(cache=True)
def dp(P, T, cand, forced, tol, lam, maxspan):
    """cand: candidate sample indices starting at a forced one and ending with it again (+n). Minimise sum(lam + (err/tol)^2)."""
    K = len(cand); cost = np.full(K, 1e18); prev = np.full(K, -1); cost[0] = 0.; o = np.zeros(4); n = P.shape[0]
    for b in range(1, K):
        for a in range(b - 1, -1, -1):
            if cand[b] - cand[a] > maxspan: break
            if cost[a] < 1e17:
                i, j = cand[a], cand[b]
                e = fit_seg(P, i, j, T[i % n, 0], T[i % n, 1], -T[j % n, 0], -T[j % n, 1], o)
                r = np.sqrt(e) / tol; c = cost[a] + lam + (r * r if r <= 1 else 1 + 40 * (r - 1))
                if c < cost[b]: cost[b] = c; prev[b] = a
            if forced[a]: break
    return cost, prev


def extrema(P, T, min_run=10.):
    """Sample indices where the tangent is exactly horizontal or vertical, ignoring wiggles smaller than the ink edge noise."""
    n = len(P); out = []
    for ax in (0, 1):                                                       # ax=1: tangent.y changes sign -> y-extremum
        s = np.sign(T[:, ax]); ch = [i for i in range(n) if s[i] != s[(i + 1) % n]]
        # merge sign changes that enclose almost no movement along ax
        changed = True
        while changed and len(ch) > 2:
            changed = False
            v = [abs(P[ch[(k + 1) % len(ch)], ax] - P[ch[k], ax]) for k in range(len(ch))]
            k = int(np.argmin(v))
            if v[k] < min_run: a, b = k, (k + 1) % len(ch); ch = [c for q, c in enumerate(ch) if q not in (a, b)]; changed = True
        out += [(i, ax) for i in ch]
    return out


def fit(poly, tol=1.6, lam=1.0, pre=1.6, tan=2.2, cand_step=2, thin=0.):
    """Closed polyline -> list of (P0, C1, C2) nodes; next node's P0 closes the segment."""
    P = resample(poly); n = len(P); P = smooth(P, min(pre, n / 24)); T = tangents(P, min(tan, n / 30))
    if thin: N = np.stack([-T[:, 1], T[:, 0]], 1); P = P + (thin(P, N) if callable(thin) else thin) * N; T = tangents(P, min(tan, n / 30))    # ink lies left of the contour: move inwards by `thin`
    ex = extrema(P, T, min_run=max(5., 0.0)); forced = {}
    for i, ax in ex:
        forced[i] = ax
        t = T[i].copy(); t[ax] = 0; T[i] = t / max(np.hypot(*t), 1e-9) if np.hypot(*t) > .3 else T[i]
    fi = sorted(forced)
    keep = []
    for i in fi:                                                            # two extrema closer than 9 units: keep first
        if keep and (i - keep[-1]) * STEP < 9: continue
        keep.append(i)
    if len(keep) > 1 and (keep[0] + n - keep[-1]) * STEP < 9: keep.pop()
    if len(keep) < 2: keep = [0, n // 2]
    s0 = keep[0]; F = set((k - s0) % n for k in keep); cand = sorted(F | set(range(0, n, cand_step))); cand = [c for c in cand if c in F or all(min(abs(c - f), n - abs(c - f)) > 4 for f in F)]
    c = np.array([s0 + k for k in cand] + [s0 + n]); f = np.array([k in F for k in cand] + [True])
    cost, prev = dp(P, T, c, f, tol, lam, max(int(520 / STEP), 8)); k = len(c) - 1; seq = []
    while k > 0: seq.append(k); k = prev[k]
    seq = [0] + seq[::-1]; o = np.zeros(4); nodes = []; worst = 0
    for a, b in zip(seq[:-1], seq[1:]):
        i, j = c[a], c[b]; e = fit_seg(P, i, j, T[i % n, 0], T[i % n, 1], -T[j % n, 0], -T[j % n, 1], o); worst = max(worst, e ** .5)
        nodes.append((tuple(P[i % n]), (o[0], o[1]), (o[2], o[3])))
    return nodes, worst
