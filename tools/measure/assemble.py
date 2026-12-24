"""Blobs + marks -> sort instances. Output work/inst.pkl: list of dicts
   sort, page, line, x (left of body blob), base (fitted baseline there), s (px per line pitch), blobs, score, right"""
import numpy as np, pickle, json
from collections import defaultdict, Counter
from blobs import PITCH, page_scale

MIN = defaultdict(lambda: .93); MIN.update({k: .90 for k in 'B F G L R X Z z oe p_ro p_per q_stroke quam rum f_f_i d_hook q_uod Q_z v_er D V M T N H S C K k Y f_l parenleft parenright l_hook d_stroke rum'.split()})
CASTABLE = 'a e i o u m n p q'.split()

RARE = 'K k X Y Z v_er Q_z parenleft parenright d_stroke'.split()


def complete(out):
    """A letter that printed in two pieces was recognised by the larger one. Of a common letter such prints are outvoted; a rare one needs them all."""
    at = defaultdict(list)
    for i in out: at[i['page']].append(i)
    for c in RARE:
        v = [i for i in out if i['sort'] == c]; k = lambda i: PITCH / i['s']; W = np.percentile([i['w'] * k(i) for i in v], 80); up = np.percentile([(i['base'] - i['y']) * k(i) for i in v], 80); down = np.percentile([(i['y'] + i['h'] - i['base']) * k(i) for i in v], 80); n = 0
        for i in v:
            named = {b for j in at[i['page']] if j is not i and j['sort'][0] not in '?-' for b in j['ids']} | set(i['ids']); x0, x1 = i['x'] - 2, i['x'] + W / k(i) + 2; y0, y1 = i['base'] - up / k(i) - 3, i['base'] + down / k(i) + 3
            for b, x, y, w, h, a, *_ in json.load(open(f'work/seg/si_{i["page"]:04d}.json'))['blobs']:
                if b not in named and x >= x0 and x + w <= x1 and y >= y0 and y + h <= y1: i['ids'].append(b); i['right'] = max(i['right'], x + w); n += 1
        print(c, len(v), 'prints,', n, 'loose pieces')


def assemble():
    mk = np.load('work/marks_si.npz'); marks = defaultdict(list)
    for r, l, q in zip(mk['R'], mk['type'], mk['q']):
        t = str(l) if q > .8 else 'other'
        marks[(int(r[0]), int(r[7]))].append(dict(t=t, i=int(r[1]), x=r[2], y=r[3], w=r[4], h=r[5], a=r[6], cx=r[2] + r[4] / 2, base=r[8]))
    out = []; meta = {}
    for name in ('front', 'body'):
        z = np.load(f'work/lab_{name}.npz'); by = defaultdict(list)
        for r, c, b, s in zip(z['R'], z['cls'], z['best'], z['sec']):
            p, i, x, y, w, h, a, j, base = r
            if c == 'Q' and h * PITCH / 83.4 < 72: c = 'O' if b > .89 else c         # a Q without its tail is the text capital O
            if c == 'O.sc' and h * PITCH / 83.4 < 38: c = '?o'                        # heading O, lower-case o and Greek omicron differ only in size
            if b >= MIN[c] or c == 'O': by[(int(p), int(j))].append(dict(c=str(c), sc=float(b), mg=float(b - s), i=int(i), x=x, y=y, w=w, h=h, a=a, base=base))
            else: by[(int(p), int(j))].append(dict(c='?' + str(c), sc=float(b), mg=0, i=int(i), x=x, y=y, w=w, h=h, a=a, base=base))
        for (p, j), B in by.items():
            if p not in meta: m_ = json.load(open(f'work/seg/si_{p:04d}.json')); meta[p] = page_scale(m_)[0]
            s = meta[p]; k = PITCH / s; B.sort(key=lambda b: b['x']); M = marks.get((p, j), []); used = set()
            for b in B:
                b['ids'] = [b['i']]; b['r'] = b['x'] + b['w']
                if b['c'] == 'gtop':
                    for g in B:
                        if g['c'] == 'gbot' and g['x'] < b['r'] and g['x'] + g['w'] > b['x']: b['c'] = 'g'; b['ids'].append(g['i']); g['c'] = '-'; b['x'] = min(b['x'], g['x']); b['r'] = max(b['r'], g['x'] + g['w'])
                    if b['c'] == 'gtop': b['c'] = '?g'
            for b in B:
                c = b['c']
                if c == 'i':
                    d = [q for q in M if q['t'] == 'dot' and q['i'] not in used and -2 < (q['cx'] - b['x']) * k < 24]
                    if d: q = min(d, key=lambda q: abs((q['cx'] - b['x']) * k - 13)); used.add(q['i']); b['ids'].append(q['i']); b['dotdx'] = (q['cx'] - b['x']) * k; b['r'] = max(b['r'], q['x'] + q['w'])
                    else:
                        d = [q for q in M if q['t'] == 'tilde' and -2 < (q['cx'] - b['x']) * k < 24]
                        b['c'] = 'i~' if d else 'dotlessi'
                        if d: b['ids'].append(d[0]['i'])
                elif c == 'ij':
                    d = sorted([q for q in M if q['t'] == 'dot' and q['i'] not in used and -2 < (q['cx'] - b['x']) * k < 48], key=lambda q: q['x'])
                    if len(d) >= 2: b['ids'] += [q['i'] for q in d[:2]]; used.update(q['i'] for q in d[:2])
                    else: b['c'] = 'ij-nodots'
                elif c in CASTABLE or c == 'que':
                    cx = b['x'] + b['w'] / 2
                    d = [q for q in M if q['t'] in ('tilde', 'long', 'tur') and b['x'] - 4 < q['cx'] < b['r'] + 6 and b['y'] - q['y'] - q['h'] > -3]
                    d.sort(key=lambda q: abs(q['cx'] - cx))
                    if d and d[0]['t'] in ('tilde', 'long'): b['c'] = c + '~'; b['ids'].append(d[0]['i'])
                    elif d and d[0]['t'] == 'tur': b['c'] = c + '^'; b['ids'].append(d[0]['i'])
                elif c == 't':
                    d = [q for q in M if q['t'] == 'tur' and b['x'] < q['cx'] < b['r'] + 16 / k]
                    if d: b['c'] = 't^'; b['ids'].append(d[0]['i']); b['r'] = max(b['r'], d[0]['x'] + d[0]['w'])
                elif c in ('period', 'comma'):
                    cx = b['x'] + b['w'] / 2
                    d = [q for q in M if abs(q['cx'] - cx) * k < 12 and q['a'] * k * k > 45 and (q['t'] == 'qtop' or (24 < (q['base'] - q['y'] - q['h'] / 2) * k < 42 and q['w'] * k < 18 and q['h'] * k < 20))]
                    if d:
                        q = min(d, key=lambda q: abs(q['cx'] - cx))
                        b['c'] = 'question' if q['t'] == 'qtop' else ('colon' if c == 'period' else 'semicolon'); b['ids'].append(q['i']); b['x'] = min(b['x'], q['x']); b['r'] = max(b['r'], q['x'] + q['w'])
            for b in B:
                if b['c'] == '-': continue
                out.append(dict(sort=b['c'], page=p, line=j, x=b['x'], y=b['y'], w=b['w'], h=b['h'], area=b['a'], base=b['base'], s=s, ids=b['ids'], score=b['sc'], margin=b['mg'], right=b['r'], dotdx=b.get('dotdx')))
    complete(out); pickle.dump(out, open('work/inst.pkl', 'wb')); return out

if __name__ == '__main__':
    I = assemble(); c = Counter(i['sort'] for i in I); print(len(I)); print('  '.join(f'{k}:{v}' for k, v in c.most_common() if '+' not in k and not k.startswith('?')))
