"""Running-head strips (scans/top) -> one line per strip. Same output format as segment.py, copy name 'top'."""
import sys, os, json, glob, numpy as np, cv2
from scipy.signal import find_peaks
from concurrent.futures import ProcessPoolExecutor
from pages import *
SCALE = 83.35                                                               # median line pitch of SI in px


def seg(f, copy='top', least=8):
    page = int(f[-8:-4]); ink = load_ink(f); lab, st, keep = components(ink); H = ink.shape[0]
    if not keep: return None
    s = st[keep]; let = (s[:, 3] > 22) & (s[:, 3] < 60) & (s[:, 2] > 6) & (s[:, 2] < 70) & (s[:, 1] > 3)
    bot = (s[:, 1] + s[:, 3]); cx = s[:, 0] + s[:, 2] / 2
    h = np.bincount(bot[let], minlength=H + 50).astype(float); h = np.convolve(h, np.ones(13), 'same'); pk, _ = find_peaks(h, distance=40, height=8)
    for p in pk:
        m = let & (np.abs(bot - p) < 14)
        if m.sum() < least: continue
        fit = robust_line(cx[m], bot[m], deg=1)
        if fit is None or fit['n'] < least - 1: continue
        sel = [(i, *map(int, st[i][:5])) for i in keep]; blobs = []
        gaps = np.diff(np.sort(cx[m]))
        for i, x, y, w, hh, a in sel:
            b = float(eval_line(fit, x + w / 2))
            if y + hh > b - 30 and y < b + 6 and y > b - 70 and hh < 75: blobs.append([i, x, y, w, hh, a, 0, b])
        # a running head is letterspaced capitals: median blob height well under text ascenders
        hs = np.median([b[4] for b in blobs if b[4] > 20])
        os.makedirs('work/seg', exist_ok=True)
        np.savez_compressed(f'work/seg/{copy}_{page:04d}.npz', ink=(np.clip(ink, 0, 1.2) / 1.2 * 255).astype(np.uint8), lab=lab.astype(np.int32))
        json.dump(dict(copy=copy, page=page, pitch=SCALE, scale=SCALE, lines=[dict(y=float(p), fit=fit)], blobs=blobs), open(f'work/seg/{copy}_{page:04d}.json', 'w'))
        return page, len(blobs), hs
    return page, 0, 0


if __name__ == '__main__':
    copy = sys.argv[1] if len(sys.argv) > 1 else 'top'; fs = sorted(glob.glob(f'scans/{copy}/*.jpg'))
    with ProcessPoolExecutor(2) as ex: r = [x for x in ex.map(seg, fs, [copy] * len(fs), [8 if int(f[-8:-4]) < 1000 else 4 for f in fs]) if x]
    print(len(fs), 'strips', sum(1 for x in r if x[1] > 0), 'with head; blobs', sum(x[1] for x in r), 'median h', np.median([x[2] for x in r if x[1]]))
