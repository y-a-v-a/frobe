"""Segment text pages into lines and glyph blobs. Output: work/seg/<copy>_<page>.npz + json.

usage: segment.py copy page [page...] [--col x0,x1]
"""
import sys, os, json, numpy as np, cv2
from scipy.signal import find_peaks
from concurrent.futures import ProcessPoolExecutor
from pages import *

OUT = 'work/seg'
ROME = 84 / 66                                                              # the scans of the second copy have 66 px per line: bring them to the size of the first


def gutter(st, shape):
    m = (st[:, 3] > 15) & (st[:, 3] < 110) & (st[:, 1] > 500)
    cov = np.zeros(shape[1])
    for x, y, w, h, a in st[m]: cov[x:x + w] += 1
    a, b = int(shape[1] * .3), int(shape[1] * .6); lo = cov[a:b] <= 2; best = (0, 0); run = 0
    for i, v in enumerate(lo):
        run = run + 1 if v else 0
        if run > best[0]: best = (run, a + i)
    return best[1] if best[0] > 35 else None


def segment(args):
    copy, page = args
    ink = load_ink(f'scans/{copy}/{page:04d}.jpg')
    if copy == 'rome': ink = np.clip(cv2.resize(ink, None, fx=ROME, fy=ROME, interpolation=cv2.INTER_CUBIC), 0, 1.2)
    ang = deskew_angle(ink); ink = rotate(ink, ang)
    lab, st, keep = components(ink)
    if page > 32:                                          # facing Greek | Latin columns: keep Latin
        g = gutter(st[keep], ink.shape)
        if g: keep = [i for i in keep if st[i, 0] >= g - 2]
    st_k = st[keep]
    # letter-like blobs define the text block
    hgt = st_k[:, 3]; wid = st_k[:, 2]
    let = (hgt > 22) & (hgt < 110) & (wid > 8) & (wid < 140)
    cyc = st_k[let, 1] + st_k[let, 3]                                       # bottoms
    H = np.bincount(np.clip(cyc, 0, ink.shape[0] - 1), minlength=ink.shape[0]).astype(float)
    H = cv2.GaussianBlur(H.reshape(-1, 1), (1, 0 or 41), 4).ravel()
    pk, _ = find_peaks(H, distance=50, height=max(H.max() * .12, .6))
    lines = []
    bot = st_k[:, 1] + st_k[:, 3]; cx = st_k[:, 0] + st_k[:, 2] / 2
    for p in pk:
        m = let & (np.abs(bot - p) < 16)
        if m.sum() < 8: continue
        f = robust_line(cx[m], bot[m])
        if f is None or f['n'] < 8: continue
        lines.append(dict(y=float(p), fit=f))
    # drop duplicates (descender lines)
    lines.sort(key=lambda l: l['y']); out = []
    for l in lines:
        if out and l['y'] - out[-1]['y'] < 60:
            if l['fit']['n'] > out[-1]['fit']['n']: out[-1] = l
        else: out.append(l)
    lines = out
    ys = np.array([l['y'] for l in lines]); d = np.diff(ys)
    pitch = float(np.median(d[(d > 70) & (d < 100)])) if len(d) else 0
    # signature line: text is set solid, so a sparse last line sits exactly one pitch lower
    if lines and pitch:
        last = lines[-1]; f = dict(last['fit']); f['c'] = f['c'][:-1] + [f['c'][-1] + pitch]
        near = [(bot[k] - eval_line(f, cx[k])) for k in range(len(keep)) if let[k]]
        if sum(abs(v) < 6 for v in near) >= 2: lines.append(dict(y=last['y'] + pitch, fit=dict(f, n=0), phantom=True))
    # assign blobs to lines
    blobs = []
    for k, i in enumerate(keep):
        x, y, w, h, a = st[i]
        c = x + w / 2; b = np.array([eval_line(l['fit'], c) for l in lines])
        if len(b) == 0: break
        # belongs to the line whose x-height band overlaps the blob the most
        top = b - pitch * .5
        ov = np.minimum(y + h, b + 1) - np.maximum(y, top)
        j = int(np.argmax(ov))
        if ov[j] < 1:                                                       # dots, macrons, commas, tails
            mid = y + h / 2; dd = np.where(mid < top, top - mid, mid - b); j = int(np.argmin(np.abs(dd)))
            if abs(dd[j]) > pitch * .42: continue
        blobs.append([int(i), int(x), int(y), int(w), int(h), int(a), j, float(b[j])])
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f'{OUT}/{copy}_{page:04d}.npz', ink=(np.clip(ink, 0, 1.2) / 1.2 * 255).astype(np.uint8), lab=lab.astype(np.int32))
    json.dump(dict(copy=copy, page=page, angle=float(ang), pitch=pitch, lines=lines, blobs=blobs), open(f'{OUT}/{copy}_{page:04d}.json', 'w'))
    rms = np.median([l['fit']['rms'] for l in lines]) if lines else 0
    return f'{copy} {page} ang {ang:.2f} lines {len(lines)} pitch {pitch:.2f} blobs {len(blobs)} baseline rms {rms:.2f}'


if __name__ == '__main__':
    copy = sys.argv[1]; pages = []
    for a in sys.argv[2:]:
        if '-' in a: s, e = map(int, a.split('-')); pages += range(s, e + 1)
        else: pages.append(int(a))
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(segment, [(copy, p) for p in pages if os.path.exists(f'scans/{copy}/{p:04d}.jpg')]): print(r, flush=True)
