"""The hairline that joins the two halves of the g. It printed in about half of all cases, so the median impression has a gap of a few units there.
Counts how often, and averages the prints that do have it -> work/link_g.npz (used by the Punch only) and research/link.json."""
import json, pickle, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import register as R
from average import grab, AOS, ALEAD
N = 1500; U = 1000 / 84; INKED = 100                                          # grab() gives 0..255 with ink at about 200


def main():
    I = pickle.load(open('work/reg.pkl', 'rb')); K = [k for k, i in enumerate(I) if i['sort'] == 'g' and i.get('q', 0) > .9]; seen = len(K); K = np.random.default_rng(1).choice(K, min(N, seen), replace=False); pages = defaultdict(list)
    for k in K: pages[I[k]['page']].append((int(k), I[k]))
    with ProcessPoolExecutor(4) as ex: S = np.stack([p for r in ex.map(grab, [(p, v, 'si') for p, v in sorted(pages.items())]) for _, p in r])
    m = json.load(open('research/metrics.json'))['sorts']['g']; at = lambda x, y: (int(((x - m['left']) / U + ALEAD) * AOS), int((R.UP - (y + m['base']) / U) * AOS)); box = lambda l, x0, x1, y0, y1: l[at(x0, y1)[1]:at(x0, y0)[1], at(x0, y0)[0]:at(x1, y0)[0]].ravel()
    amount = (S > INKED).reshape(len(S), -1).sum(1); order = np.argsort(amount); joined = np.zeros(len(S), bool)
    for i, s in enumerate(S):                                                 # is the ink of the bowl's left side one piece with the ink of the link?
        c, l = cv2.connectedComponents((s > INKED).astype(np.uint8)); u, v = np.bincount(box(l, 20, 60, 220, 280), minlength=c), np.bincount(box(l, 200, 280, -60, 0), minlength=c); u[0] = v[0] = 0; joined[i] = u.argmax() == v.argmax() and u.max() > 0
    fifth = [round(float(joined[q].mean()), 3) for q in np.array_split(order, 5)]; full = np.load('work/avg/g.npz')['med'].max(); med = np.median(S[joined], 0); np.savez_compressed('work/link_g.npz', med=(med * full / med.max()).astype(np.float32), n=int(joined.sum()))
    out = dict(prints=len(S), seen=seen, joined=round(float(joined.mean()), 3), light_to_heavy=fifth); json.dump(out, open('research/link.json', 'w'), indent=1); print(out)


if __name__ == '__main__': main()
