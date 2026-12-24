"""Template classification of blobs by shift-tolerant normalised correlation; leftovers are re-clustered."""
import sys, numpy as np, cv2
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from blobs import UP, DOWN, WID
h, w = (UP + DOWN) // 2, (WID + 6) // 2

def read_labels(fn):
    L = {}
    for ln in open(fn):
        t = ln.split('#')[0].split()
        if t:
            for k in t[1:]: L[int(k)] = t[0]
    return L

def shifts(T, r=2):
    out = []
    T = T.reshape(-1, h, w)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            out.append(np.array([cv2.warpAffine(t, M, (w, h)) for t in T]).reshape(len(T), -1))
    return np.stack(out, 1)                                                 # T,S,P

def ncc(F, T, r=2, bs=8000):
    S = shifts(T, r); nT, nS, P = S.shape; S = S.reshape(-1, P); S = S / np.linalg.norm(S, axis=1, keepdims=True)
    out = np.zeros((len(F), nT), np.float32); arg = np.zeros((len(F), nT), np.int16)
    for a in range(0, len(F), bs):
        X = F[a:a + bs].astype(np.float32); X /= np.maximum(np.linalg.norm(X, axis=1, keepdims=True), 1e-6)
        C = (X @ S.T).reshape(len(X), nT, nS); out[a:a + bs] = C.max(2); arg[a:a + bs] = C.argmax(2)
    return out, arg

def sheet(means, names, fn, cols=16):
    S = []
    for m, nme in zip(means, names):
        t = 255 - np.clip(m.reshape(h, w) * 255, 0, 255).astype(np.uint8); t = cv2.resize(t, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        t[UP, :] = np.minimum(t[UP, :], 200); t = cv2.copyMakeBorder(t, 16, 2, 2, 2, cv2.BORDER_CONSTANT, value=235)
        cv2.putText(t, nme, (2, 12), 0, .42, 0, 1, cv2.LINE_AA); S.append(t)
    while len(S) % cols: S.append(np.full_like(S[0], 255))
    cv2.imwrite(fn, np.vstack([np.hstack(S[i:i + cols]) for i in range(0, len(S), cols)]))

if __name__ == '__main__':
    z = np.load('work/cl_si.npz'); F = z['F'].astype(np.float32) / 200; lab = z['lab']; means = z['means'].astype(np.float32)
    L = read_labels('research/labels_pass1.txt')
    ids = sorted(L); T = means[ids]; names = [L[i] for i in ids]
    C, _ = ncc(F, T); uniq = sorted(set(names)); G = np.stack([C[:, [i for i, n in enumerate(names) if n == u]].max(1) for u in uniq], 1)
    o = np.argsort(-G, 1); best = G[np.arange(len(G)), o[:, 0]]; sec = G[np.arange(len(G)), o[:, 1]]
    ok = (best > .93)
    print('classified', ok.mean()); 
    for k, u in enumerate(uniq): print(u, ((o[:, 0] == k) & ok).sum(), end='  ')
    rest = np.where(~ok & (F.sum(1) > 25))[0]; print('\nrest', len(rest))
    K = 256; Z = PCA(50, random_state=0).fit_transform(F[rest]); km = KMeans(K, n_init=2, random_state=0).fit(Z)
    cnt = np.bincount(km.labels_, minlength=K); od = np.argsort(-cnt); M = [F[rest][km.labels_ == k].mean(0) for k in od]
    sheet(M[:128], [f'{i}:{cnt[k]}' for i, k in enumerate(od[:128])], 'work/rest_0.png'); sheet(M[128:], [f'{i + 128}:{cnt[k]}' for i, k in enumerate(od[128:])], 'work/rest_1.png')
    ren = np.empty(K, int); ren[od] = np.arange(K)
    np.savez_compressed('work/rest.npz', rest=rest, lab=ren[km.labels_], means=np.array(M), uniq=uniq, cls=o[:, 0], best=best, sec=sec)
