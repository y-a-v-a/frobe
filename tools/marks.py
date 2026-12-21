"""Cluster marks that sit above the x-height; attach each to the base blob beneath. Output work/marks_<name>.npz"""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from blobs import *
MW, MH = 60, 44                                                            # window: 60 wide, from 24 to 68 above baseline

def one(cp):
    copy, page = cp; m, ink, lab = load(copy, page); s = m['scale']; k = PITCH / s; F = []; R = []
    B = np.array(m['blobs'], float); bases = [b for b in m['blobs'] if (b[7] - b[2]) * k > 14 and (b[2] + b[4] - b[7]) * k > -14]
    for i, x, y, w, h, a, j, base in m['blobs']:
        bot = (y + h - base) * k; top = (base - y) * k
        if not (bot < -22 and top < 78 and a > 14 and w * k < 58): continue
        x0, y0, x1, y1 = max(x - 2, 0), max(y - 2, 0), x + w + 2, y + h + 2
        loc = cv2.dilate((lab[y0:y1, x0:x1] == i).astype(np.float32), np.ones((3, 3)))
        p = patch(ink[y0:y1, x0:x1] * loc, x - x0 + w / 2, base - y0, s, up=68, down=-24, wid=MW - 6, lead=MW / 2 - 0)
        c = [b for b in bases if b[6] == j and b[1] - 6 / k <= x + w / 2 <= b[1] + b[3] + 6 / k and b[2] + b[4] > y + h and b[2] > y + h - 4]
        c.sort(key=lambda b: abs(b[1] + b[3] / 2 - x - w / 2)); par = c[0][0] if c else 0
        F.append(p[:, :MW].ravel()); R.append((page, i, x, y, w, h, a, j, base, par, (x + w / 2 - (c[0][1] if c else 0)) * k))
    return np.array(F, np.float32), np.array(R, float)

if __name__ == '__main__':
    name, copy, K = sys.argv[1], sys.argv[2], int(sys.argv[3]); pages = []
    for r in sys.argv[4:]:
        s, e = (map(int, r.split('-')) if '-' in r else (int(r), int(r))); pages += [p for p in range(s, e + 1) if os.path.exists(f'work/seg/{copy}_{p:04d}.json')]
    with ProcessPoolExecutor(4) as ex: r = [x for x in ex.map(one, [(copy, p) for p in pages]) if len(x[0])]
    F = np.concatenate([x for x, _ in r]); R = np.concatenate([y for _, y in r]); print(F.shape)
    km = KMeans(K, n_init=2, random_state=0).fit(PCA(30, random_state=0).fit_transform(F)); cnt = np.bincount(km.labels_, minlength=K); od = np.argsort(-cnt)
    ren = np.empty(K, int); ren[od] = np.arange(K); lab = ren[km.labels_]; M = np.array([F[lab == k].mean(0) for k in range(K)])
    np.savez_compressed(f'work/marks_{name}.npz', R=R, lab=lab, means=M)
    S = []
    for k in range(K):
        t = 255 - np.clip(M[k].reshape(MH, MW) * 255, 0, 255).astype(np.uint8); t = cv2.resize(t, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        t = cv2.copyMakeBorder(t, 16, 2, 2, 2, cv2.BORDER_CONSTANT, value=235); cv2.putText(t, f'{k}:{(lab == k).sum()}', (2, 12), 0, .4, 0, 1); S.append(t)
    while len(S) % 16: S.append(np.full_like(S[0], 255))
    cv2.imwrite(f'work/marks_{name}.png', np.vstack([np.hstack(S[i:i + 16]) for i in range(0, len(S), 16)]))
