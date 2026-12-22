"""Is a letter really one letter? Look for sorts cast from more than one punch: split every class in two on shape
(after removing overall inking), and report how separate the halves are. Writes work/variants.png and research/variants.json."""
import glob, json, pickle, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
import register as R
N = 700


def grab(a):
    p, items = a; ink, lab = R.page(p); out = []
    for k, it in items:
        src, x0, y0 = R.source(ink, lab, it); P = R.warp(src, x0, y0, it, it['W'], it['dx'], it['dy'], os=2); c = P[P > .55]; g = np.median(c) if c.size > 20 else 1.; out.append((k, np.clip(cv2.GaussianBlur(P / g, (0, 0), 1.2), 0, 1).astype(np.float16)))
    return out


if __name__ == '__main__':
    I = pickle.load(open('work/reg.pkl', 'rb')); by = defaultdict(list); rng = np.random.default_rng(5)
    for k, i in enumerate(I):
        if i.get('q', 0) > .945: by[i['sort']].append(k)
    by = {c: (v if len(v) <= N else list(rng.choice(v, N, replace=False))) for c, v in by.items() if len(v) >= 60 and c not in ('dotlessi', 'zgreek', 'period', 'comma', 'slash', 'slash_2', 'hyphen', 'hyphen_2', 'hyphen_3') and not c.endswith('.sc')}
    pages = defaultdict(list)
    for v in by.values():
        for k in v: pages[I[k]['page']].append((k, I[k]))
    st = defaultdict(list)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(grab, sorted(pages.items())):
            for k, P in r: st[I[k]['sort']].append((k, P))
    res = {}; rows = []
    for c, v in sorted(st.items()):
        X = np.stack([P for _, P in v]).astype(np.float32); m = X.mean(0); D = (X - m).reshape(len(X), -1)
        edge = m * (1 - m); e = (edge / np.linalg.norm(edge)).ravel(); D = D - np.outer(D @ e, e)                                         # inking = uniform change along the edge
        Z = PCA(6, random_state=0).fit_transform(D); km = KMeans(2, n_init=8, random_state=0).fit(Z); a, b = Z[km.labels_ == 0], Z[km.labels_ == 1]; ax = a.mean(0) - b.mean(0); L = np.linalg.norm(ax); t = Z @ (ax / L)
        # ashman-like separation along the axis between the halves; about 2.6 for one normal cloud cut in two
        s = np.sqrt(((t[km.labels_ == 0].var() + t[km.labels_ == 1].var()) / 2)); sep = float(L / s); h, _ = np.histogram(t, 24); res[c] = dict(n=len(v), sep=round(sep, 2), share=round(float(min(len(a), len(b)) / len(v)), 2))
        rows.append((sep, c, X[km.labels_ == 0].mean(0), X[km.labels_ == 1].mean(0), h, len(a), len(b)))
    rows.sort(key=lambda r: -r[0]); T = []
    for sep, c, a, b, h, na, nb in rows[:40]:
        w = 190; f = lambda q: cv2.copyMakeBorder(q[:, :w], 0, 0, 0, max(0, w - q.shape[1]), cv2.BORDER_CONSTANT, value=0.)
        a, b = f(a), f(b); d = np.stack([1 - b, 1 - (a + b) / 2, 1 - a], 2); g = np.ones((a.shape[0], 60, 3), np.float32)
        for j, q in enumerate(h): cv2.rectangle(g, (2 + j * 2, 200), (3 + j * 2, int(200 - 120 * q / h.max())), (0, 0, 0), -1)
        t = np.hstack([np.repeat(1 - a[..., None], 3, 2), np.repeat(1 - b[..., None], 3, 2), d, g]); t = (np.clip(t, 0, 1) * 255).astype(np.uint8); cv2.putText(t, f'{c} {sep:.2f} {na}/{nb}', (3, 14), 0, .5, (0, 0, 200), 1, cv2.LINE_AA); T.append(t[:215])
    while len(T) % 4: T.append(np.full_like(T[0], 255))
    cv2.imwrite('work/variants.png', np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)])); json.dump(res, open('research/variants.json', 'w'), indent=0); print([(r[1], round(r[0], 2)) for r in rows])
