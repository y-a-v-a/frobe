"""How heavily was each averaged sort inked, compared with the letters around it?

Rare sorts come from a handful of places, often margins and signature lines, where the press bit harder. For every instance we
compare its neighbours on the page with their own class averages; the mean difference is the local gain (contour offset in units/1000).
Output research/impression.json: sort -> local gain of the instances that were averaged. draw.py takes that gain out again.
"""
import glob, json, pickle, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import register as R
from average import AOS, ALEAD
U = 1000 / 84


def geom(m):
    c, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE); return float(m.sum()), sum(cv2.arcLength(k, True) for k in c) * .95


def page(a):
    p, items, G, copy = a; ink, lab = R.page(p, copy); out = []
    for k, it in items:
        src, x0, y0 = R.source(ink, lab, it, m=ALEAD + 4); P = R.warp(src, x0, y0, it, it['W'] + 12, it['dx'], it['dy'], os=3, lead=ALEAD)
        core = P[P > .55]; g = np.median(core) if core.size > 20 else 1.; A = float((P / g > .5).sum()) * (AOS / 3) ** 2; a0, l0 = G[it['sort']]; out.append((k, (A - a0) / l0 / AOS * U))
    return out


REF = {'si': 'a b c d e f g h i l m n o p q r s t u I E A V H N longs'.split(), 'top': [c + '.sc' for c in 'ACDEGHILMNOPRSTV']}


def measure(copy):
    I = pickle.load(open(f'work/reg{R.sfx(copy)}.pkl', 'rb')); G = {}; ids = {}; have = {x['sort'] for x in I}
    for f in glob.glob('work/avg/*.npz'):
        z = np.load(f); c = str(z['sort'])
        if c in have and (copy == 'top') == ((c.endswith('.sc') and c != 'R_rum.sc') or c[0] == '#'): G[c] = geom(z['med'] > .5); ids[c] = z['ids']
    bypage = defaultdict(list); rng = np.random.default_rng(3)
    for k, i in enumerate(I):
        if i['sort'] in REF[copy] and i.get('q', 0) > .93: bypage[i['page']].append(k)
    need = {}
    for c in G:
        for k in (ids[c] if len(ids[c]) <= 40 else rng.choice(ids[c], 40, replace=False)):
            i = I[int(k)]; cand = bypage[i['page']]; d = [abs(I[j]['base'] - i['base']) + .35 * abs(I[j]['x'] - i['x']) for j in cand]; need[(c, int(k))] = [cand[q] for q in np.argsort(d)[:14] if cand[q] != k]
    use = {j for v in need.values() for j in v}; pages = defaultdict(list)
    for j in use: pages[I[j]['page']].append((j, I[j]))
    g = {}
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(page, [(p, v, G, copy) for p, v in sorted(pages.items())]): g.update(r)
    return {c: round(float(np.mean([np.median([g[j] for j in v]) for (cc, k), v in need.items() if cc == c and v])), 2) for c in G}


if __name__ == '__main__':
    res = measure('si'); res.update(measure('top'))
    res['X'] = 8.7                                                          # measured against the I and V of the same marginal chapter numbers (12 places), not the text beside them
    json.dump(dict(sorted(res.items())), open('research/impression.json', 'w'), indent=0); print(sorted(res.items(), key=lambda t: t[1]))
