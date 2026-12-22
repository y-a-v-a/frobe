"""The semicolon. The Latin has exactly one, on scan 324 (Acts 17): "ad Athenas ; & accepto mandato". It is the question mark of the
Greek type, borrowed from the other case. The Greek column has hundreds of them, so the shape is measured there; its height comes from the
one in the Latin. Looks for the mark of scan 324 in the Greek column of every third page and adds what it finds to work/inst.pkl.
"""
import json, pickle, numpy as np, cv2
from concurrent.futures import ProcessPoolExecutor
import register as R
from blobs import page_scale
from colons import find
from pages import usable
PAGE, LINE, LEAST = 324, 22, .88


def scale(p): return page_scale(json.load(open(f'work/seg/si_{p:04d}.json')))[0]


def item(p, lab, x, y, base, s, line):
    """The two blobs (dot and comma) in the window of the template."""
    k = s / 84; w = lab[max(y, 0):y + int(56 * k), max(x, 0):x + int(23 * k)]; n, c = np.unique(w[w > 0], return_counts=True); ids = []
    for i, a in zip(n, c):
        yy, xx = np.nonzero(lab[max(y - 20, 0):y + 90, max(x - 40, 0):x + 70] == i)
        if a > 25 and len(yy) < 1.25 * a: ids.append((int(i), yy.min(), yy.max() + 1, xx.min(), xx.max() + 1, len(yy)))
    if len(ids) != 2: return None                                           # touches a letter
    x0 = min(i[3] for i in ids) + max(x - 40, 0); x1 = max(i[4] for i in ids) + max(x - 40, 0); y0 = min(i[1] for i in ids) + max(y - 20, 0); y1 = max(i[2] for i in ids) + max(y - 20, 0)
    return dict(sort='semicolon', page=p, line=line, x=x0, y=y0, w=x1 - x0, h=y1 - y0, area=sum(i[5] for i in ids), base=base, s=s, ids=[i[0] for i in ids], score=1., margin=1., right=x1, dotdx=None)


def search(a):
    p, T, st = a; ink, lab = R.page(p); s = scale(p); g = ink[:, :int(ink.shape[1] * .52)]; T = cv2.resize(T, None, fx=s / st, fy=s / st, interpolation=cv2.INTER_CUBIC); f = lambda m: cv2.GaussianBlur(m, (0, 0), .7)
    r = cv2.matchTemplate(f(g), f(T), cv2.TM_CCOEFF_NORMED); m = cv2.boxFilter(g, -1, T.shape[::-1], anchor=(0, 0), borderType=cv2.BORDER_CONSTANT)[:r.shape[0], :r.shape[1]]; r = np.where((m > .6 * T.mean()) & (m < 1.6 * T.mean()), r, 0).astype(np.float32); out = []
    while True:
        _, v, _, (x, y) = cv2.minMaxLoc(r)
        if v < LEAST: return out
        it = item(p, lab, x, y, y + 40 * s / 84, s, -1); r[max(y - 20, 0):y + 20, max(x - 20, 0):x + 20] = 0
        if it: out.append(dict(it, score=float(v)))


if __name__ == '__main__':
    I = [i for i in pickle.load(open('work/inst.pkl', 'rb')) if i['sort'] != 'semicolon']; near = [(i['right'], i['base']) for i in I if i['page'] == PAGE and i['sort'][0] not in '?-' and i['sort'] not in ('period', 'comma')]
    q = next(q for _, q in find(PAGE, near) if q['line'] == LINE); ink, lab = R.page(PAGE); x, y = int(q['x']) - 5, int(round(q['base'])) - 40; T = (ink * np.isin(lab, q['ids']))[y:y + 56, x:x + 23].copy(); own = set(q['ids']); new = [dict(q, sort='semicolon', s=scale(PAGE))]
    for i in I:
        if i['page'] == PAGE and own & set(i['ids']): i['sort'] = '?semicolon'
    pages = [p for p in range(37, 587, 3) if usable('si', p) and p != PAGE]
    with ProcessPoolExecutor(3) as ex: new += [i for r in ex.map(search, [(p, T, scale(PAGE)) for p in pages]) for i in r]
    pickle.dump(I + new, open('work/inst.pkl', 'wb')); print(len(new), 'semicolons')
