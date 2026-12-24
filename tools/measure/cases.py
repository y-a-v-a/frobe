"""Two type cases? Several sorts exist in two or more versions, mixed at random in the case. If the mix changes along the book, the type came from another case.
Finds the stretch of pages whose mix differs most from the rest, from the letters alone (nothing about sheets or page numbers goes in). Writes research/cases.json."""
import json, pickle, numpy as np
from collections import defaultdict
KIND = {'hyphens': ['hyphen', 'hyphen_2', 'hyphen_3', 'slash', 'slash_2'], 'rum': ['rum', 'R_rum.sc'], 'H': ['H', 'H_2'], 'que': ['que', 'que_2']}
WIDE = {'S': 12, 'M': 9, 'Q': 22, 'B': 4, 'q_stroke': 12, 'p_ro': 17, 'u': 26}   # castings.py: units, the dip between narrow and wide


def counts():
    C = {k: defaultdict(lambda n=len(v): np.zeros(n)) for k, v in KIND.items()}; C.update({k: defaultdict(lambda: np.zeros(2)) for k in WIDE}); of = {s: (k, j) for k, v in KIND.items() for j, s in enumerate(v)}
    for i in pickle.load(open('work/reg.pkl', 'rb')):
        if i['sort'] in of and i.get('q', 0) >= .8: k, j = of[i['sort']]; C[k][i['page']][j] += 1
    from castings import split
    for c, (n, w) in split().items():
        for j, v in enumerate((n, w)):
            for x, _ in v: C[c][x['page']][j] += 1
    return {k: np.stack([v[p] if p in v else np.zeros(len(next(iter(v.values())))) for p in range(600)]) for k, v in C.items()}


def fit(n): t = n.sum(-1, keepdims=True); return (n * np.log(np.where(n > 0, n, 1) / np.where(t > 0, t, 1))).sum(-1)     # log likelihood of counts under their own mix


def stretch(C, lo=6, hi=587, least=24):
    """The pages a..b-1 that gain most when they get a mix of their own."""
    cum = {k: np.vstack([np.zeros(v.shape[1]), np.cumsum(v, 0)]) for k, v in C.items()}; a, b = np.meshgrid(np.arange(lo, hi), np.arange(lo, hi), indexing='ij'); G = np.zeros(a.shape)
    for k, c in cum.items(): inn = c[b] - c[a]; all_ = c[hi] - c[lo]; G += fit(np.where((b > a)[..., None], inn, 0)) + fit(np.where((b > a)[..., None], all_ - inn, all_)) - fit(all_)
    G[b - a < least] = -1; i = np.unravel_index(G.argmax(), G.shape); return int(a[i]), int(b[i]), float(G[i]), G, a, b


if __name__ == '__main__':
    C = counts(); a, b, g, G, A, B = stretch(C); print('own mix: scans', a, 'to', b - 1, 'gain', round(g, 1)); ok = G > g - 3; print('first page between', A[ok].min(), A[ok].max(), ' last page between', B[ok].min() - 1, B[ok].max() - 1)
    alone = {k: stretch({k: v}) for k, v in C.items()}; print({k: (v[0], v[1] - 1, round(v[2], 1)) for k, v in alone.items()})
    rng = np.random.default_rng(0); null = []
    for _ in range(60): o = np.concatenate([np.arange(6), 6 + rng.permutation(581), np.arange(587, 600)]); null.append(stretch({k: v[o] for k, v in C.items()})[2])
    print('gain with shuffled pages: median', round(np.median(null), 1), 'highest', round(max(null), 1))
    S = {'steep hyphens': ('hyphens', [3, 4], [0, 1, 2]), 'long among sloped': ('hyphens', [2], [1]), 'wide S': ('S', [1], [0]), 'wide M': ('M', [1], [0]), 'small capital R for -rum': ('rum', [1], [0])}; part = [(6, a), (a, b), (b, 587)]
    out = dict(scans=[a, b - 1], gain=round(g, 1), first=[int(A[ok].min()), int(A[ok].max())], last=[int(B[ok].min()) - 1, int(B[ok].max()) - 1], shuffled=round(max(null), 1), series={})
    for n, (k, y, z) in S.items():
        v = np.stack([C[k][:, y].sum(1), C[k][:, y + z].sum(1)], 1).astype(int); out['series'][n] = [v[p].tolist() for p in range(600)]; print(n, [(int(v[p:q, 0].sum()), int(v[p:q, 1].sum()), f'{100 * v[p:q, 0].sum() / v[p:q, 1].sum():.0f}%') for p, q in part])
    json.dump(out, open('research/cases.json', 'w'), separators=(',', ':'))
