"""Second castings: letters whose right side comes in two widths although the face is the same.

For each letter below, the gap to the next letter falls into two groups. This splits the prints by that gap,
averages both groups and compares the outlines: 'within' is the noise (two halves of one group), 'between' the difference.
Writes research/castings.json.
"""
import json, pickle
from collections import defaultdict
import numpy as np
from average import grab
from halves import edge, gap
from metrics import load

CUT = {'S': 12, 'Q': 22, 'M': 9, 'B': 4, 'q_stroke': 12, 'p_ro': 17, 'u': 26}    # units: the dip between the two groups


def split():
    I = load(); M = json.load(open('research/metrics.json'))['sorts']; reg = {(i['page'], i['ids'][0]): i for i in I}
    L = defaultdict(list); K = defaultdict(lambda: ([], []))
    for i in pickle.load(open('work/inst.pkl', 'rb')): L[i['page'], i['line']].append(i)
    for v in L.values():
        v.sort(key=lambda i: i['x'])
        for a, b in zip(v, v[1:]):
            if a['sort'] not in CUT: continue
            x, y = (reg.get((q['page'], q['ids'][0])) for q in (a, b))
            if x is None or y is None or y['sort'] not in M: continue
            k = 84 / x['s']
            if (b['x'] - a['right']) * k >= 9: continue
            e = (y['X'] - x['X']) * k * 1000 / 84 - M[x['sort']]['right'] - M[y['sort']]['left']
            if abs(e) < 55: K[a['sort']][int(e > CUT[a['sort']])].append((x, e))
    return K


def med(v):
    P = []
    for p in sorted({i['page'] for i in v}): P += [q for _, q in grab((p, [(0, i) for i in v if i['page'] == p], 'si'))]
    return np.median(np.stack(P), 0).astype(np.float32) / 200


if __name__ == '__main__':
    rng = np.random.default_rng(1); out = {}; rms = lambda p, q: float(np.sqrt((gap(edge(p), edge(q)) ** 2).mean()))
    for c, (n, w) in sorted(split().items()):
        h = min(len(n), len(w), 180) // 2; a, b = ([v[i][0] for i in rng.permutation(len(v))] for v in (n, w))
        A1, A2, B1, B2 = med(a[:h]), med(a[h:2 * h]), med(b[:h]), med(b[h:2 * h])
        out[c] = dict(narrow=len(n), wide=len(w), wider_by=round(float(np.median([e for _, e in w]) - np.median([e for _, e in n]))), within=round((rms(A1, A2) + rms(B1, B2)) / 2, 1), between=round((rms(A1, B1) + rms(A2, B2)) / 2, 1)); print(c, out[c], flush=True)
    json.dump(out, open('research/castings.json', 'w'), indent=1)
