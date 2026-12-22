"""The colon. Rare in the Latin of this book, and easy to miss because most dots above dots belong to question marks or to the Greek.

A search through all Latin lines and running heads for one lozenge above another, right after a letter, ranked by likeness to the
first few finds, and confirmed by eye: 19 places. The same search with a comma below found no semicolon.
18 of them are one sort, whose upper dot never printed whole. The one on scan 577 is another: two lozenges like the period, further apart
(302 units instead of 234). It is not averaged here; supplement.py sets it as colon.alt.
Replaces the colon entries of work/inst.pkl. Page 10000 + n means the strip scans/top/n.
"""
import json, os, pickle, numpy as np
TEXT = [220, 244]                                                       # in running text
HEADS = [15, 29, 109, 133, 391, 467, 529, 535]                               # headings on pages that were measured in full
STRIPS = [327, 353, 365, 404, 407, 537, 561, 567]                            # headings of other pages
S0 = 83.35


def find(page, left):
    """All pairs of small blobs, one above the other, that follow a letter in `left` (right edge, baseline)."""
    copy, p = ('top', page - 10000) if page >= 10000 else ('si', page); B = json.load(open(f'work/seg/{copy}_{p:04d}.json'))['blobs']; out = []
    small = [b for b in B if 7 <= b[3] <= 22 and 8 <= b[4] <= 26 and b[5] > 45]
    for lo in small:
        for up in small:
            x, w = min(lo[1], up[1]), max(lo[1] + lo[3], up[1] + up[3]) - min(lo[1], up[1]); dx = up[1] + up[3] / 2 - lo[1] - lo[3] / 2; dy = lo[2] + lo[4] / 2 - up[2] - up[4] / 2
            if abs(dx) > 7 or not 12 < dy < 34: continue
            y1 = lo[2] + lo[4]; n = [l for l in left if -3 < x - l[0] < 48 and abs(l[1] - y1) < 9]
            if not n or any(b[0] not in (lo[0], up[0]) and b[5] > 25 and b[2] < y1 and b[2] + b[4] > up[2] + 4 and b[1] < x + w + 1 and b[1] + b[3] > x - 1 for b in B): continue
            sq = sum(abs(b[3] - 17) + abs(b[4] - 17) for b in (lo, up)) + abs(dy - 21)    # a lozenge is as high as it is wide
            out.append((sq, dict(sort='colon', page=page, line=lo[6], x=x, y=up[2], w=w, h=y1 - up[2], area=lo[5] + up[5], base=lo[7], ids=[lo[0], up[0]], score=1., margin=1., right=x + w, dotdx=None)))
    return out


if __name__ == '__main__':
    I = pickle.load(open('work/inst.pkl', 'rb')); T = pickle.load(open('work/inst_top.pkl', 'rb')); I = [i for i in I if not (i['sort'] == 'colon' and i['margin'] == 1.)]; new = []
    for p in TEXT + HEADS + [10000 + p for p in STRIPS]:
        near = [i for i in (T if p >= 10000 else I) if i['page'] == p % 10000 and i['sort'][0] not in '?-' and i['sort'] not in ('period', 'comma', 'zgreek')]
        c = find(p, [(i['right'], i['base']) for i in near])
        if p not in TEXT: top = min(i['base'] for i in near if i['sort'].endswith('.sc')); c = [q for q in c if abs(q[1]['base'] - top) < 300 and any(i['sort'].endswith('.sc') and -3 < q[1]['x'] - i['right'] < 48 and abs(i['base'] - q[1]['base']) < 12 for i in near)]
        if not c: print('none on', p); continue
        q = min(c, key=lambda t: t[0])[1]; s = [i['s'] for i in near if abs(i['base'] - q['base']) < 60]; q['s'] = float(np.median(s)) if s else S0; new.append(q)
    own = {(q['page'], b) for q in new for b in q['ids']}

    def clean(L):                                                            # renamed, not removed: average.py refers to instances by number
        for i in L:
            if i['sort'] == 'colon' and i['margin'] != 1.: i['sort'] = '?colon'          # question marks, mostly
            elif i['sort'] != 'colon' and any((i['page'], b) in own for b in i['ids']): i['sort'] = '?dot'      # a colon's dot, taken for a period
        return L

    pickle.dump(clean(I) + new, open('work/inst.pkl', 'wb'))
    if os.path.exists('work/reg.pkl'): G = clean(pickle.load(open('work/reg.pkl', 'rb'))); pickle.dump(G, open('work/reg.pkl', 'wb'))
    print(len(new), 'colons')
