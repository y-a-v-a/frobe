"""First pass: unsupervised shape clusters of base blobs -> contact sheets for labelling by eye."""
import sys, numpy as np, cv2, json, glob
from concurrent.futures import ProcessPoolExecutor
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from blobs import *

def one(cp):
    copy, page = cp
    m, ink, lab = load(copy, page); s = m['scale']; F = []; R = []
    for i, x, y, w, h, a, j, base in m['blobs']:
        w1, h1 = w * PITCH / s, h * PITCH / s; top = (base - y) * PITCH / s; bot = (y + h - base) * PITCH / s
        if top < 14 and h1 < 12 and w1 < 12 and a < 40: continue            # specks
        if bot < -22: continue                                              # marks above x-height: later
        if w1 > 125 or h1 > 110 or w1 < 4: continue
        x0, y0, x1, y1 = max(x - 2, 0), max(y - 2, 0), x + w + 2, y + h + 2
        loc = np.zeros_like(ink[y0:y1, x0:x1]); loc[lab[y0:y1, x0:x1] == i] = 1
        loc = cv2.dilate(loc, np.ones((3, 3)))
        sub = ink[y0:y1, x0:x1] * loc
        p = patch(sub, x - x0, base - y0, s)
        F.append(cv2.resize(p, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).ravel()); R.append((page, i, x, y, w, h, a, j, base))
    return np.array(F, np.float32), np.array(R, float)

if __name__ == '__main__':
    copy = sys.argv[1]; K = int(sys.argv[2]); out = sys.argv[3]
    pages = sorted(int(f[-9:-5]) for f in glob.glob(f'work/seg/{copy}_*.json'))
    if len(sys.argv) > 4: a, b = map(int, sys.argv[4].split('-')); pages = [p for p in pages if a <= p <= b]
    with ProcessPoolExecutor(4) as ex: r = list(ex.map(one, [(copy, p) for p in pages]))
    F = np.concatenate([a for a, _ in r]); R = np.concatenate([b for _, b in r]); print(F.shape)
    Z = PCA(50, random_state=0).fit_transform(F)
    km = KMeans(K, n_init=2, random_state=0, max_iter=100).fit(Z)
    lab = km.labels_; order = np.argsort(-np.bincount(lab, minlength=K))
    h, w = (UP + DOWN) // 2, (WID + 6) // 2
    means = np.array([F[lab == k].mean(0) for k in order]); cnt = np.array([(lab == k).sum() for k in order])
    ren = np.empty(K, int); ren[order] = np.arange(K); lab = ren[lab]
    np.savez_compressed(out, F=(F * 200).clip(0, 255).astype(np.uint8), R=R, lab=lab, means=means)
    cols = 16; per = 128
    for sidx in range(0, K, per):
        S = []
        for k in range(sidx, min(K, sidx + per)):
            t = 255 - np.clip(means[k].reshape(h, w) * 255, 0, 255).astype(np.uint8)
            t = cv2.resize(t, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)[:, :118]
            t[UP, :] = np.minimum(t[UP, :], 200); t = cv2.copyMakeBorder(t, 16, 2, 2, 2, cv2.BORDER_CONSTANT, value=235)
            cv2.putText(t, f'{k}:{cnt[k]}', (2, 12), 0, .42, 0, 1, cv2.LINE_AA); S.append(t)
        while len(S) % cols: S.append(np.full_like(S[0], 255))
        cv2.imwrite(out.replace('.npz', f'_{sidx // per}.png'), np.vstack([np.hstack(S[i:i + cols]) for i in range(0, len(S), cols)]))
