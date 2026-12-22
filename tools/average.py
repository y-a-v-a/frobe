"""High-resolution median impression per sort. Output work/avg/<sort>.npz: med, mean, lo, hi (ink quantiles), n, and sample crops.
usage: average.py [si|top] [sort,sort..]   (with a list: only these are averaged again)"""
import os, sys, pickle, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import register as R
AOS, MAXN, ALEAD = 6, 360, 24                                             # wider lead than register.LEAD: some tildes overhang far to the left
DROP = {'quam', 'f_f_i', 'ij-nodots', 'n`', 'o`', 'semicolon'}                # misreadings, or Greek
ONLY = {'K': (141, 145)}                                                      # K has lost its upper arm in the other two signatures


def grab(a):
    p, items, copy = a; ink, lab = R.page(p, copy); out = []
    for k, it in items:
        src, x0, y0 = R.source(ink, lab, it, m=ALEAD + 4); P = R.warp(src, x0, y0, it, it['W'] + 12, it['dx'], it['dy'], os=AOS, lead=ALEAD)
        core = P[P > .55]; g = np.median(core) if core.size > 50 else 1.
        out.append((k, (np.clip(P / g, 0, 1.25) * 200).astype(np.uint8)))
    return out


def shape_offset(a, b): return float(np.sum(a) - np.sum(b))


if __name__ == '__main__':
    copy = sys.argv[1] if len(sys.argv) > 1 else 'si'; I = pickle.load(open(f'work/reg{R.sfx(copy)}.pkl', 'rb')); by = defaultdict(list); rng = np.random.default_rng(7)
    for k, i in enumerate(I):
        c = i['sort']
        if c in DROP or (copy == 'si' and c.endswith('.sc') and c != 'R_rum.sc') or (c in ONLY and i['page'] not in ONLY[c]): continue
        if i.get('q', 0) > 0: by[i['sort']].append(k)
    only = set(sys.argv[2].split(',')) if len(sys.argv) > 2 else None; pick = {}
    for c, v in by.items():
        if only and c not in only: continue
        q = np.array([I[k]['q'] for k in v]); n = len(v)
        cut = np.percentile(q, 50 if n > 400 else 25 if n > 12 else 0); v = [k for k, qq in zip(v, q) if qq >= cut]
        if len(v) > MAXN: v = list(rng.choice(v, MAXN, replace=False))
        pick[c] = v
    pages = defaultdict(list)
    for c, v in pick.items():
        for k in v: pages[I[k]['page']].append((k, I[k]))
    st = defaultdict(list)
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(grab, [(p, v, copy) for p, v in sorted(pages.items())]):
            for k, P in r: st[I[k]['sort']].append((k, P))
    os.makedirs('work/avg', exist_ok=True)
    if copy == 'si' and not only: [os.remove(f'work/avg/{f}') for f in os.listdir('work/avg')]
    for c, v in st.items():
        S = np.stack([P for _, P in v]); f = S.astype(np.float32) / 200
        q = np.percentile(S, [15, 50, 85], axis=0) / 200 if len(S) > 2 else np.stack([f.mean(0)] * 3)
        np.savez_compressed(f'work/avg/{c.replace("~", "_tilde").replace("^", "_hook").replace("`", "_grave")}.npz', sort=c, med=q[1].astype(np.float32), lo=q[0].astype(np.float32), hi=q[2].astype(np.float32), mean=f.mean(0), n=len(S), total=len(by[c]), ids=np.array([k for k, _ in v]))
    print(len(st), 'sorts', {c: len(v) for c, v in sorted(st.items(), key=lambda t: len(t[1]))[:40]})
