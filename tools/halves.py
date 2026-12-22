"""Split-half test: is a bump in an outline Froben's or noise? The impressions of a sort are dealt into two halves, each half is
averaged on its own, and the two 50 % edges are compared. What both halves show is in the type; what only one shows is noise.
usage: halves.py [sort ...]   (all, or only these again) -> research/halves.json (rms distance between the half outlines / sqrt 2 = expected error of the full average)"""
import json, pickle, sys, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from average import grab, AOS, ALEAD, DROP
from outline import contours, resample, area
import register as R
U = 1000 / 84


def edge(a): return max(contours(a, AOS, R.UP, ALEAD, U, min_area=350), key=lambda c: abs(area(c)))


def gap(A, B):
    A, B = resample(A), resample(B); d = np.sqrt(((A[:, None] - B[None]) ** 2).sum(-1)); return d.min(1)


if __name__ == '__main__':
    I = pickle.load(open('work/reg.pkl', 'rb')); T = pickle.load(open('work/reg_top.pkl', 'rb')); top = {i['sort'] for i in T}; first = len(I); I = [i if i['sort'] not in top else {**i, 'q': 0} for i in I] + T; want = sys.argv[1:]; by = defaultdict(list); out = {}
    for k, i in enumerate(I):
        if i.get('q', 0) > 0 and i['sort'] not in DROP and (not want or i['sort'] in want): by[i['sort']].append(k)
    from sorts import SORT
    pick = {}; batches = [[]]
    for s, v in sorted(by.items()):
        if s not in SORT or len(v) < 8: continue
        q = np.array([I[k]['q'] for k in v]); v = [k for k, x in zip(v, q) if x >= np.percentile(q, 50 if len(v) > 400 else 25)]; rng = np.random.default_rng(3); rng.shuffle(v); pick[s] = v[:360]
        if sum(len(pick[d]) for d in batches[-1]) > 9000: batches.append([])
        batches[-1].append(s)
    for batch in batches:
        pg = defaultdict(list)
        for s in batch:
            for k in pick[s]: pg['si' if k < first else 'top', I[k]['page']].append((k, I[k]))
        with ProcessPoolExecutor(3) as ex: S = dict(x for r in ex.map(grab, [(p, w, c) for (c, p), w in sorted(pg.items())]) for x in r)
        for s in batch:
            v = pick[s]; a, b = (np.median(np.stack([S[k] for k in h]), axis=0).astype(np.float32) / 200 for h in (v[::2], v[1::2])); g = gap(edge(a), edge(b)); out[s] = [len(v), round(float(np.sqrt((g ** 2).mean()) / 2 ** .5 / 2 ** .5), 2)]
            if want: cv2.imwrite(f'work/half_{s}.png', np.stack([1 - b, 1 - np.maximum(a, b) * .0 - b * .5 - a * .5, 1 - a], 2).clip(0, 1) * 255); print(s, out[s], 'max', g.max().round(1))
    if want: out = {**json.load(open('research/halves.json')), **out}
    json.dump(dict(sorted(out.items())), open('research/halves.json', 'w'), indent=0)
    if not want: print(sorted((v[1], k, v[0]) for k, v in out.items())[-25:])
