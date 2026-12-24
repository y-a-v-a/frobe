"""Label every blob of a page range with the template library. Output work/lab_<name>.npz; re-clusters what is left.

usage: label.py name copy a-b [a-b..] [--rest K]
"""
import sys, glob, os, numpy as np
from concurrent.futures import ProcessPoolExecutor
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from cluster import one
from classify import ncc, sheet
from pages import usable
BATCH = 40                                                                  # pages at a time: the patches of the whole book would need 12 GB

if __name__ == '__main__':
    name, copy = sys.argv[1:3]; K = 0; pages = []
    a = sys.argv[3:]
    if '--rest' in a: i = a.index('--rest'); K = int(a[i + 1]); a = a[:i]
    for r in a:
        s, e = (map(int, r.split('-')) if '-' in r else (int(r), int(r)))
        pages += [p for p in range(s, e + 1) if usable(copy, p)]
    z = np.load('research/templates.npz'); T = z['T'].astype(np.float32) / 200; names = z['names']; uniq = sorted(set(names)); F, R, G, left = [], [], [], []
    with ProcessPoolExecutor(4) as ex:
        for b in range(0, len(pages), BATCH):
            r = list(ex.map(one, [(copy, p) for p in pages[b:b + BATCH]])); f = np.concatenate([x for x, _ in r]); R += [y for _, y in r]; C, _ = ncc(f, T); g = np.stack([C[:, names == u].max(1) for u in uniq], 1); G.append(g)
            if K: F.append(f[(g.max(1) < .90) & (f.sum(1) > 25)]); left.append(np.where((g.max(1) < .90) & (f.sum(1) > 25))[0] + sum(map(len, G[:-1])))   # only the leftovers are clustered again
    R = np.concatenate(R); G = np.concatenate(G); F = np.concatenate(F) if K else None
    o = np.argsort(-G, 1)[:, :2]; best = G[np.arange(len(G)), o[:, 0]]; sec = G[np.arange(len(G)), o[:, 1]]
    np.savez_compressed(f'work/lab_{name}.npz', R=R, cls=np.array(uniq)[o[:, 0]], cls2=np.array(uniq)[o[:, 1]], best=best, sec=sec)
    ok = best > .93; print(len(G), 'blobs, matched', round(ok.mean(), 4))
    u, c = np.unique(np.array(uniq)[o[:, 0]][ok], return_counts=True); print(*[f'{x}:{n}' for x, n in sorted(zip(u, c), key=lambda t: -t[1])])
    if K:
        rest = np.concatenate(left); Z = PCA(50, random_state=0).fit_transform(F); km = KMeans(K, n_init=2, random_state=0).fit(Z)
        cnt = np.bincount(km.labels_, minlength=K); od = np.argsort(-cnt); M = np.array([F[km.labels_ == k].mean(0) for k in od])
        ren = np.empty(K, int); ren[od] = np.arange(K)
        np.savez_compressed(f'work/rest_{name}.npz', rest=rest, R=R[rest], lab=ren[km.labels_], means=M)
        for s in range(0, K, 128): sheet(M[s:s + 128], [f'{i + s}:{cnt[k]}' for i, k in enumerate(od[s:s + 128])], f'work/rest_{name}_{s // 128}.png')
