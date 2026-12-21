"""Classify marks that sit above the x-height (dots, tildes, hooks) by template. Output work/marks_<copy>.npz"""
import sys, os, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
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

def classify(F):
    z = np.load('research/mark_templates.npz'); T = z['T'].astype(np.float32) / 200; T = T / np.linalg.norm(T, axis=1, keepdims=True)
    S = np.concatenate([np.stack([np.roll(np.roll(t.reshape(MH, MW), dy, 0), dx, 1).ravel() for t in T]) for dy in range(-6, 7, 2) for dx in (-2, 0, 2)])
    names = np.tile(z['names'], 21); X = F / np.maximum(np.linalg.norm(F, axis=1, keepdims=True), 1e-6); C = X @ S.T; k = C.argmax(1)
    return names[k], C.max(1)


if __name__ == '__main__':
    copy = sys.argv[1]; pages = []
    for r in sys.argv[2:]:
        s, e = (map(int, r.split('-')) if '-' in r else (int(r), int(r))); pages += [p for p in range(s, e + 1) if os.path.exists(f'work/seg/{copy}_{p:04d}.json')]
    with ProcessPoolExecutor(4) as ex: r = [x for x in ex.map(one, [(copy, p) for p in pages]) if len(x[0])]
    F = np.concatenate([x for x, _ in r]); R = np.concatenate([y for _, y in r]); t, q = classify(F)
    np.savez_compressed(f'work/marks_{copy}.npz', R=R, type=t, q=q); u, c = np.unique(t[q > .8], return_counts=True); print(len(F), 'marks', dict(zip(u, c)), 'unclear', (q <= .8).sum())
