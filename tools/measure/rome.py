"""Does a second copy of the book help the rarest letters?

K, k, X and Y occur mainly as signatures, four times each. The copy in Rome was printed from the same formes, so it has the same pieces of
type once more, but its scans are coarser (66 px per line instead of 84, stronger JPEG compression).

usage: rome.py label      sorts on the Rome pages -> work/reg_rome.pkl, registered to the templates of the main copy
       rome.py test       common letters rebuilt from as few prints as K has, with and without Rome, against their full average
       rome.py average    K k X Y from both copies -> work/avg/*.npz (run after average.py)
"""
import glob, json, pickle, sys, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import register as R
from average import AOS, ALEAD, grab
PAGES = [164, 166, 168, 170, 303, 304, 305, 307, 313, 315, 317, 319, 325, 327, 329, 331, 489, 490, 492, 494]   # signatures K, X, Y, Z and k
KNOWN = 'a b d e h i l m n o p q r s t u longs c f g A C D E H I M N P Q R S T V B L'.split()
RARE = 'K k Y'.split()                                                      # everything else has more than ten prints in the main copy
N = 768                                                                     # square in which letters are filtered


def label():
    from cluster import one; from classify import ncc; from register import lk
    pages = sorted(int(f[-9:-5]) for f in glob.glob('work/seg/rome_*.json'))
    with ProcessPoolExecutor(4) as ex: r = list(ex.map(one, [('rome', p) for p in pages]))
    F = np.concatenate([x for x, _ in r]); B = np.concatenate([y for _, y in r]); z = np.load('research/templates.npz'); T = z['T'].astype(np.float32) / 200; names = z['names']; uniq = np.array(sorted(set(names)))
    C, _ = ncc(F, T); G = np.stack([C[:, names == u].max(1) for u in uniq], 1); k = G.argmax(1); best = G.max(1); out = []; scale = {}; tm = np.load('work/tmpl.npz')
    from blobs import page_scale
    for b, c, q in zip(B, uniq[k], best):
        p, i, x, y, w, h, a, j, base = b; p = int(p); c = str(c)
        if p not in scale: scale[p] = page_scale(json.load(open(f'work/seg/rome_{p:04d}.json')))[0]
        if c == 'Q' and h * 84 / scale[p] < 72: c = 'O'
        if q < (.84 if c in RARE else .88) or c not in KNOWN + list('KXYZk') or c not in tm.files: continue
        out.append(dict(sort=c, page=p, line=int(j), x=x, y=y, w=w, h=h, area=a, base=base, s=scale[p], ids=[int(i)], score=float(q), margin=0, right=x + w, dotdx=None, W=tm[c].shape[1] / R.OS))
    pages = defaultdict(list)
    for n, it in enumerate(out): pages[it['page']].append((n, it))
    with ProcessPoolExecutor(4) as ex:
        for res, _ in ex.map(R.work, [(p, v, False, 'rome', '') for p, v in sorted(pages.items())]):
            for n, dx, dy, q, g in res: out[n].update(dx=dx, dy=dy, q=q, g=g)
    pickle.dump(out, open('work/reg_rome.pkl', 'wb')); c = defaultdict(list)
    for i in out: c[i['sort']].append(i['q'])
    print({k: (len(v), round(float(np.median(v)), 3)) for k, v in sorted(c.items())})


def grabs(I, ids, copy):
    pg = defaultdict(list)
    for k in ids: pg[I[k]['page']].append((k, I[k]))
    with ProcessPoolExecutor(3) as ex: return {k: P for r in ex.map(grab, [(p, v, copy) for p, v in sorted(pg.items())]) for k, P in r}


def pad(P): q = np.zeros((N, N), np.float32); h, w = P.shape; w = min(w, N); q[:min(h, N), :w] = P[:N, :w]; return q


def radial(n):
    f = np.fft.fftfreq(n); r = np.hypot(f[:, None], f[None]); return r


def fit_filter(pairs, bins=80, top=.12):
    """Gain per spatial frequency that brings averages of Rome prints as close as possible to the main copy (least squares: a Wiener filter)."""
    r = radial(N); ix = np.minimum((r / top * bins).astype(int), bins); num = np.zeros(bins + 1); den = np.zeros(bins + 1)       # a little ridge keeps the gain near 1 where letters have no detail
    for si, ro in pairs:
        A, B = np.fft.fft2(pad(si)), np.fft.fft2(pad(ro)); num += np.bincount(ix.ravel(), (A * B.conj()).real.ravel(), bins + 1); den += np.bincount(ix.ravel(), (abs(B) ** 2).ravel(), bins + 1)
    n = np.bincount(ix.ravel(), minlength=bins + 1); e = 2e-4 * den[:4].sum() / n[:4].sum() * n; g = np.convolve(np.pad((num + e) / (den + e), 1, 'edge'), [.25, .5, .25], 'valid'); return g, np.interp(r / top * bins - .5, np.arange(bins + 1), g)


def apply(H, P): return np.fft.ifft2(np.fft.fft2(pad(P)) * H).real.astype(np.float32)[:P.shape[0], :P.shape[1]]


def level(P, ref):
    """Shift the ink edge of P so that it encloses the same area as `ref`: inking is judged elsewhere, here only shape counts."""
    a = (ref > .5).sum(); v = np.sort(P.ravel())[::-1]; return P - v[min(int(a), len(v) - 1)] + .5


def test(trials=6, n=4):
    """Common letters, as rare as K. Truth: the average of the main copy (up to 360 prints), the test prints left out."""
    from halves import edge, gap
    S = pickle.load(open('work/reg.pkl', 'rb')); O = pickle.load(open('work/reg_rome.pkl', 'rb')); rng = np.random.default_rng(11); bs = defaultdict(list); bo = defaultdict(list)
    for k, i in enumerate(S):
        if i.get('q', 0) > .9: bs[i['sort']].append(k)
    for k, i in enumerate(O):
        if i.get('q', 0) > .85: bo[i['sort']].append(k)
    use = [c for c in KNOWN if len(bs[c]) > 150 and len(bo[c]) >= 2 * n]; ps, po = {}, {}
    for c in use: ps[c] = list(rng.choice(bs[c], min(len(bs[c]), 100), replace=False)); po[c] = list(rng.choice(bo[c], min(len(bo[c]), 60), replace=False))
    print(len(use), 'letters', {c: len(po[c]) for c in use}, flush=True); GS = grabs(S, [k for c in use for k in ps[c]], 'si'); GO = grabs(O, [k for c in use for k in po[c]], 'rome'); del S, O
    mean = lambda G, ks: np.median(np.stack([G[k] for k in ks]), 0).astype(np.float32) / 200
    res = defaultdict(list); half = len(use) // 2
    for fold in (0, 1):                                                         # the filter is learned on one half of the letters and judged on the other
        learn, judge = use[fold::2], use[1 - fold::2]; T = {c: mean(GS, ps[c]) for c in use}
        w = lambda c, G, ks: G[:, :T[c].shape[1]] if G.shape[1] >= T[c].shape[1] else np.pad(G, ((0, 0), (0, T[c].shape[1] - G.shape[1])))
        pairs = [(T[c], w(c, mean(GO, rng.choice(po[c], n, replace=False)), 0)) for c in learn for _ in range(3)]; g, H = fit_filter(pairs)
        for c in judge:
            for _ in range(trials):
                q = rng.choice(ps[c], n, replace=False); rest = [k for k in ps[c] if k not in set(q)]; truth = mean(GS, rest); E = edge(truth); a = mean(GS, q); b = w(c, mean(GO, rng.choice(po[c], n, replace=False)), 0); f = apply(H, b)
                for name, P in {'4 main': a, '4 Rome': b, '4 Rome sharpened': f, '4+4 plain': (a + b) / 2, '4+4 sharpened': (a + f) / 2, '4+4 sharpened, 2:1': (2 * a + f) / 3, '4+4 sharpened, 1:2': (a + 2 * f) / 3, '8 main': mean(GS, rng.choice(ps[c], 2 * n, replace=False))}.items():
                    try: d = gap(edge(level(P, truth)), E); res[name].append(np.sqrt((d ** 2).mean()))
                    except ValueError: res[name].append(np.nan)
    print('filter gain by frequency', np.round(g[::8], 2))
    for k, v in res.items(): print(f'{k:22s} rms error {np.nanmedian(v):.2f} units   90 % {np.nanpercentile(v, 90):.2f}   n {len(v)}')
    json.dump({k: round(float(np.nanmedian(v)), 2) for k, v in res.items()}, open('research/rome.json', 'w'), indent=0)


def average():
    O = pickle.load(open('work/reg_rome.pkl', 'rb')); rng = np.random.default_rng(1516); by = defaultdict(list)
    for k, i in enumerate(O):
        if i.get('q', 0) > .85: by[i['sort']].append(k)
    use = [c for c in KNOWN if len(by[c]) >= 8]; avg = lambda c: dict(np.load(f'work/avg/{c}.npz')); fit = lambda P, w: P[:, :w] if P.shape[1] >= w else np.pad(P, ((0, 0), (0, w - P.shape[1])))
    pick = {c: [rng.choice(by[c], 4, replace=False) for _ in range(3)] for c in use}; G = grabs(O, sorted({int(k) for v in pick.values() for q in v for k in q} | {k for c in RARE for k in by[c]}), 'rome'); med = lambda ks: np.median(np.stack([G[int(k)] for k in ks]), 0).astype(np.float32) / 200
    pairs = [(avg(c)['med'], fit(med(q), avg(c)['med'].shape[1])) for c in use for q in pick[c]]; g, H = fit_filter(pairs); print('gain', np.round(g[::8], 2))
    for c in RARE:
        z = avg(c); a = z['med']; b = level(apply(H, fit(med(by[c]), a.shape[1])), a); n = int(z['n']); m = len(by[c])
        if z.get('rome', 0): sys.exit('already mixed: run average.py first')
        z.update(med=((n * a + m * b) / (n + m)).astype(np.float32), n=n + m, total=int(z['total']) + m, rome=m); np.savez_compressed(f'work/avg/{c}.npz', **z); print(c, n, '+', m, 'prints, correlation', round(float(np.corrcoef(a.ravel(), b.ravel())[0, 1]), 3))


if __name__ == '__main__':
    {'label': label, 'test': test, 'average': average}.get(sys.argv[1], lambda: None)()
