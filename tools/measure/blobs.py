"""Load segmented pages and cut normalised blob patches (scale: 1 line pitch = 84 px, x from blob left, y from baseline)."""
import json, glob, numpy as np, cv2
from pages import eval_line

PITCH = 84.0            # normal scale of patches
UP, DOWN, WID = 72, 34, 130


def page_scale(meta):
    """Exact line pitch of a page by regression over line index, measured at column centre."""
    ys = np.array([l['y'] for l in meta['lines']]); xs = np.array([l['fit']['x0'] for l in meta['lines']])
    p0 = meta['pitch']; idx = np.round((ys - ys[0]) / p0).astype(int)
    idx = np.concatenate([[0], np.cumsum(np.round(np.diff(ys) / p0))])
    xc = np.median(xs); y = np.array([eval_line(l['fit'], xc) for l in meta['lines']])
    ok = np.ones(len(y), bool)
    for _ in range(5):
        c = np.polyfit(idx[ok], y[ok], 1); r = y - np.polyval(c, idx); ok = np.abs(r) < 3
        if ok.sum() < 6: break
    d = np.diff(y); d = d[np.abs(d - p0) < 3]                                  # neighbours only: for pages where a heading breaks the regular leading
    if (ok.sum() < 6 or abs(c[0] - np.median(d)) > .8) and len(d) >= 6: return float(d.mean()), float(d.std()), idx
    return float(c[0]), float(np.sqrt(np.mean(r[ok] ** 2))), idx


def load(copy, page):
    m = json.load(open(f'work/seg/{copy}_{page:04d}.json')); z = np.load(f'work/seg/{copy}_{page:04d}.npz')
    if 'scale' not in m: m['scale'], m['pitch_rms'], m['idx'] = page_scale(m)
    return m, z['ink'].astype(np.float32) / 255 * 1.2, z['lab']


def patch(ink, x, base, s, mask=None, up=UP, down=DOWN, wid=WID, over=1.0, lead=6):
    """Resample so that output pixel (i,j) = type coords; over = oversampling factor."""
    k = s / PITCH / over
    M = np.float32([[k, 0, x - lead * s / PITCH + (k - 1) / 2], [0, k, base - up * s / PITCH + (k - 1) / 2]])
    size = (int((wid + lead) * over), int((up + down) * over))
    src = ink if mask is None else ink * mask
    return cv2.warpAffine(src, M, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderValue=0)
