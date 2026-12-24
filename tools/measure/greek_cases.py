"""The question of cases.py, put to the Greek alone: does the mix of versions of the accented letters (greek.py) change along the book, and where?
No Latin letter goes in, and nothing about sheets or page numbers. Writes research/greek_cases.json."""
import json, numpy as np
from cases import fit, stretch
LO, HI, LEAST = 36, 587, 12


def counts():
    V = json.load(open('research/greek_versions.json')); z = np.load('work/greek_off.npz'); C = {}
    for s, v in V.items():
        if v['punches'] > 1: a = z[s]; a = a[a[:, 3] > 0][:, 2:].astype(int); C[s] = np.zeros((600, len(v['n']))); np.add.at(C[s], (a[:, 0], a[:, 1] - 1), 1)
    return C


def own(C):
    """Log likelihood of every run of pages under a mix of its own."""
    N = HI - LO; L = np.zeros((N + 1, N + 1))
    for n in C.values(): c = np.vstack([np.zeros(n.shape[1]), np.cumsum(n[LO:HI], 0)]); L += np.triu(fit(np.maximum(c[None] - c[:, None], 0)))
    i, j = np.indices(L.shape); L[(j - i) < LEAST] = -1e9; return L


def breaks(L, K=5):
    """The best 1, 2 ... K breaks and what each number of breaks gains over the one before."""
    N = len(L) - 1; best = [L[0]]; back = [None]; out = []
    for _ in range(K): q = best[-1][:, None] + L; back.append(q.argmax(0)); best.append(q.max(0))
    for k in range(1, K + 1):
        e, cut = N, []
        for m in range(k, 0, -1): e = back[m][e]; cut.append(int(e) + LO)
        out.append((cut[::-1], round(float(best[k][N] - best[k - 1][N]), 1)))
    return out


if __name__ == '__main__':
    C = counts(); L = own(C); B = breaks(L); rng = np.random.default_rng(0); null = {}
    for kind, w in (('pages', 1), ('blocks of 12 pages', 12)):
        g = []
        for _ in range(40):
            b = np.array_split(np.arange(LO, HI), (HI - LO) // w); o = np.arange(600); o[LO:HI] = np.concatenate([b[t] for t in rng.permutation(len(b))]); g.append([t[1] for t in breaks(own({k: v[o] for k, v in C.items()}), 2)])
        null[kind] = np.max(g, 0).tolist()
    T = L[0][:, None] + L + L[:, -1][None]; near = np.argwhere(T > T.max() - 3) + LO; a, b = B[1][0]
    print('breaks', B, '\nshuffled at most', null, '\nfirst break between', near[:, 0].min(), near[:, 0].max(), 'second', near[:, 1].min(), near[:, 1].max())
    part = [(LO, a), (a, b), (b, 517), (517, HI)]; series = {}
    for n, (s, j) in {'a_smooth': ('a_smooth', 1), 'u_rough': ('u_rough', 2), 'w_circ': ('w_circ', 1)}.items(): v = np.stack([C[s][:, j], C[s].sum(1)], 1).astype(int); series[n] = v.tolist(); print(n, 'version', j + 1, [(int(v[p:q, 0].sum()), int(v[p:q, 1].sum()), f'{100 * v[p:q, 0].sum() / v[p:q, 1].sum():.0f}%') for p, q in part])
    apart = lambda x, y: round(sum(float(fit(n[x[0]:x[1]].sum(0)) + fit(n[y[0]:y[1]].sum(0)) - fit(n[x[0]:x[1]].sum(0) + n[y[0]:y[1]].sum(0))) for n in C.values()), 1)
    d = {f'{i + 1}-{j + 1}': apart(part[i], part[j]) for j in range(4) for i in range(j)}; print('how far apart the four parts are', d)
    json.dump(dict(letters=len(C), prints=int(sum(n[LO:HI].sum() for n in C.values())), breaks=B, shuffled=null, first=[int(near[:, 0].min()), int(near[:, 0].max())], second=[int(near[:, 1].min()), int(near[:, 1].max())], parts=part, apart=d, series=series), open('research/greek_cases.json', 'w'), separators=(',', ':'))
