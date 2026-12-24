"""Page image -> flat-fielded ink map -> text lines with fitted baselines.

Ink map: 0 = bare paper, 1 = solid ink. All later measurements use this map, never raw pixels,
so uneven lighting and paper tone do not leak into the letterforms.
"""
import json, os, numpy as np, cv2
HELD_OUT = {224}                                                            # folio 192, the test page of john.py: segmented there, never measured


def load_ink(path):
    im = cv2.imread(path).astype(np.float32)
    g = 0.15 * im[..., 0] + 0.35 * im[..., 1] + 0.5 * im[..., 2]          # red-weighted: suppresses foxing
    s = 8
    small = cv2.resize(g, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA)
    bg = cv2.morphologyEx(small, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
    bg = cv2.GaussianBlur(bg, (0, 0), 8)
    bg = cv2.resize(bg, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LINEAR)
    d = np.clip(1 - g / np.maximum(bg, 1), 0, 1)
    # paper sits a little below bg (closing is biased to bright): re-zero on the paper mode
    h, e = np.histogram(d, 400, (0, 0.4)); d -= e[np.argmax(h[1:]) + 1]
    core = d[d > 0.3]
    black = np.percentile(core, 60) if core.size > 5000 else 0.7           # typical solid ink
    return np.clip(d / black, 0, 1.2).astype(np.float32)


def rotate(ink, deg):
    h, w = ink.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1)
    return cv2.warpAffine(ink, M, (w, h), flags=cv2.INTER_CUBIC, borderValue=0)


def deskew_angle(ink):
    s = cv2.resize(ink, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    def score(a):
        p = rotate(s, a).sum(1); return np.square(np.diff(p)).sum()
    best = max(np.arange(-3, 3.01, .25), key=score)
    return max(np.arange(best - .25, best + .251, .05), key=score)


def components(ink, thr=0.5, min_area=12):
    b = (ink > thr).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
    keep = [i for i in range(1, n) if st[i, 4] >= min_area]
    return lab, st, keep


def robust_line(x, y, deg=2, tol=2.5, it=8):
    """Fit a baseline through component bottoms; descenders/commas are outliers below it."""
    x = np.asarray(x, float); y = np.asarray(y, float)
    x0, sx = x.mean(), max(np.ptp(x) / 2, 1)
    u = (x - x0) / sx
    rng = np.random.default_rng(0); best = None
    for _ in range(200):                                                    # RANSAC on straight lines first
        i, j = rng.choice(len(u), 2, replace=False)
        if abs(u[i] - u[j]) < .4: continue
        m = (y[j] - y[i]) / (u[j] - u[i]); r = y - (y[i] + m * (u - u[i]))
        k = (np.abs(r) < tol * 1.6).sum()
        if best is None or k > best[0]: best = (k, m, y[i] - m * u[i])
    if best is None: return None
    r = y - (best[1] * u + best[2]); ok = np.abs(r) < tol * 1.6
    for _ in range(it):
        if ok.sum() < 6: return None
        c = np.polyfit(u[ok], y[ok], deg if ok.sum() > 14 else 1)
        r = y - np.polyval(c, u); ok = np.abs(r) < tol
    return dict(c=c.tolist(), x0=float(x0), sx=float(sx), n=int(ok.sum()), rms=float(np.sqrt(np.mean(r[ok] ** 2))))


def eval_line(f, x):
    return np.polyval(f['c'], (np.asarray(x, float) - f['x0']) / f['sx'])


def usable(copy, page):
    """Segmented, not blank, and not the page kept for the test."""
    f = f'work/seg/{copy}_{page:04d}.json'
    return page not in HELD_OUT and os.path.exists(f) and len(json.load(open(f))['lines']) > 3
