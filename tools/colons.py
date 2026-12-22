"""The colon. Easy to miss, because most dots above dots belong to question marks or to the Greek.

A search through all Latin lines and headings for one lozenge above another, right after a letter, ranked by likeness to the first few
finds, and confirmed by eye: 28 places. 25 of them are one sort, with dots wider than a period; its upper dot takes ink differently every
time, from a few specks to a full ring, as if it stood a hair too low in the metal. Three have two clean lozenges the size of a period: scans
300 and 335 (dots as far apart as in the common colon) and 577 (further apart). Those are not averaged here; supplement.py sets the clean
colon from two periods.
Replaces the colon entries of work/inst.pkl.
"""
import json, os, pickle, numpy as np
TEXT = [50, 54, 132, 220, 244, 246, 380, 449, 488]                       # in running text
HEADS = [15, 29, 109, 133, 327, 353, 365, 391, 404, 407, 467, 529, 535, 537, 561, 567]     # after a heading
CLEAN = [300, 335, 577]
S0 = 83.35


def find(page, left):
    """All pairs of small blobs, one above the other, that follow a letter in `left` (right edge, baseline)."""
    B = json.load(open(f'work/seg/si_{page:04d}.json'))['blobs']; out = []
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


def whole(q):
    """The upper dot often breaks up into specks: all of them belong to the colon."""
    B = {b[0]: b for b in json.load(open(f'work/seg/si_{q["page"]:04d}.json'))['blobs']}; lo = B[q['ids'][0]]; cx = lo[1] + lo[3] / 2; foot = lo[2] + lo[4]
    q['ids'] += [i for i, b in B.items() if i not in q['ids'] and cx - 12 < b[1] and b[1] + b[3] < cx + 15 and foot - 42 < b[2] and b[2] + b[4] < lo[2] + 3 and b[5] < 200]
    own = [B[i] for i in q['ids']]; x0 = min(b[1] for b in own); y0 = min(b[2] for b in own); q.update(x=x0, y=y0, w=max(b[1] + b[3] for b in own) - x0, h=foot - y0); q['right'] = q['x'] + q['w']; return q


if __name__ == '__main__':
    I = pickle.load(open('work/inst.pkl', 'rb')); I = [i for i in I if not (i['sort'] == 'colon' and i['margin'] == 1.)]; new = []
    for p in TEXT + HEADS:
        near = [i for i in I if i['page'] == p and i['sort'][0] not in '?-' and i['sort'] not in ('period', 'comma', 'zgreek')]
        c = find(p, [(i['right'], i['base']) for i in near])
        if p not in TEXT: top = min(i['base'] for i in near if i['sort'].endswith('.sc')); c = [q for q in c if abs(q[1]['base'] - top) < 40]
        if not c: print('none on', p); continue
        q = min(c, key=lambda t: t[0])[1]; s = [i['s'] for i in near if abs(i['base'] - q['base']) < 60]; q['s'] = float(np.median(s)) if s else S0; new.append(whole(q))
    own = {(q['page'], b) for q in new for b in q['ids']}

    def clean(L):                                                            # renamed, not removed: average.py refers to instances by number
        for i in L:
            if i['sort'] == 'colon' and i['margin'] != 1.: i['sort'] = '?colon'          # question marks, mostly
            elif i['sort'] != 'colon' and any((i['page'], b) in own for b in i['ids']): i['sort'] = '?dot'      # a colon's dot, taken for a period
        return L

    pickle.dump(clean(I) + new, open('work/inst.pkl', 'wb'))
    if os.path.exists('work/reg.pkl'): G = clean(pickle.load(open('work/reg.pkl', 'rb'))); pickle.dump(G, open('work/reg.pkl', 'wb'))
    print(len(new), 'colons')
