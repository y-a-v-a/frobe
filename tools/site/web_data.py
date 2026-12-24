"""Everything the web pages need, as plain scripts and images (scripts, not JSON, so the pages also work when opened straight from disk).
web/data/font-*.js    per cut: outlines and metrics from the UFO, the built OTF as base64
web/data/evidence.js  per glyph: counts, bearings, where its average impression and samples sit
web/data/study.js     distributions behind the findings
web/data/ink.js       light and heavy prints, corners and strokes, for the part on Punch;  web/img/g-joined.webp
web/data/john.js      folio 192 set with the font;  web/img/john-*.{webp,jpg}
web/img/avg/*.webp    median impressions;  web/img/seen/*.webp  ten impressions of each sort, picked at random, straight from the scans
"""
import json, os, pickle, shutil, sys, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from fontTools.ufoLib.filenames import userNameToFileName
import register as R
from pages import rotate
from segment import ROME
from rome import RARE
from average import AOS, ALEAD
from sorts import SORT
from web_font import font, dump
from cut import CUTS, evidence as facts
U = 1000 / 84; WEB = 'web'


def files(names):
    """Distinct file names on case-insensitive disks too (H -> H_, h -> h), by the UFO rule."""
    seen = set(); out = {}
    for n in names: f = userNameToFileName(n, seen); seen.add(f.lower()); out[n] = f
    return out


def crop(a):
    """Colour crops from the scan, one em tall and as wide as the sort's window, baseline level."""
    copy, p, items = a; copy = 'si' if copy == 'greek' else copy
    m = json.load(open(f'work/seg/{copy}_{p:04d}.json')); im = cv2.imread(f'scans/{copy}/{p:04d}.jpg'); h, w = im.shape[:2]
    if copy == 'rome': im = cv2.resize(im, None, fx=ROME, fy=ROME, interpolation=cv2.INTER_CUBIC); h, w = im.shape[:2]
    if m.get('angle'): im = cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    out = []
    for key, x, y, k, wid in items:                                           # x: glyph origin, y: baseline, k: px per unit
        z = .144; M = np.float32([[k / z, 0, x - 60 * k], [0, k / z, y - 760 * k]]); W = int((wid + 120) * z)
        out.append((key, cv2.warpAffine(im, M, (W, int(1100 * z)), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)))
    return out


def evidence(f):
    hv = json.load(open('research/halves.json')); ev, pu = (json.load(open(facts(c))) for c in CUTS); M = json.load(open('research/metrics.json'))['sorts']; second = json.load(open('research/castings.json')); fn = files(f.glyphOrder); back = {v[0]: k for k, v in SORT.items()}; T = {}; rng = np.random.default_rng(1516); jobs = defaultdict(list)
    for d in ('avg', 'seen'): shutil.rmtree(f'{WEB}/img/{d}', ignore_errors=True); os.makedirs(f'{WEB}/img/{d}')
    I = {'si': pickle.load(open('work/reg.pkl', 'rb')), 'top': pickle.load(open('work/reg_top.pkl', 'rb')), 'rome': pickle.load(open('work/reg_rome.pkl', 'rb')), 'greek': pickle.load(open('work/reg_greek.pkl', 'rb'))}; by = {c: defaultdict(list) for c in I}
    for c in I:
        for i in I[c]:
            if i.get('q', 0) > .8: by[c][i['sort']].append(i)
    for n in sorted(f.glyphOrder, key=lambda n: bool(ev.get(n, {}).get('greek'))):        # the Greek last, so that the random draw for the letters stays what it was
        e = ev.get(n, {}); g = f[n]; t = dict(s=e.get('status') == 'attested', note=e.get('note', ''))
        if t['s'] and n != 'space':
            greek = e.get('greek'); s = e['sort'] if greek else back[n]; m = dict(left=e['shift'][0], base=-e['shift'][1]) if greek else M[s]; z = np.load(f'work/avg/{s.replace("~", "_tilde").replace("^", "_hook").replace("`", "_grave")}.npz'); a = z['med']; H, W = a.shape
            ys, xs = np.nonzero(a > .06); x0, x1, y0, y1 = max(xs.min() - 6, 0), min(xs.max() + 7, W), max(ys.min() - 6, 0), min(ys.max() + 7, H)
            rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8); rgba[..., 3] = np.clip(a[y0:y1, x0:x1], 0, 1) * 255; rgba[..., 2] = 255; rgba[..., 1] = 40; rgba[..., 0] = 24   # red ink on nothing
            cv2.imwrite(f'{WEB}/img/avg/{fn[n]}.webp', cv2.resize(rgba, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 82])
            u = U / AOS; t.update(img=[round(float((x0 - .0) * u - ALEAD * U + m['left']), 1), round(float(R.UP * U - y0 * u - m['base']), 1), round(float((x1 - x0) * u), 1), round(float((y1 - y0) * u), 1)], file=fn[n], seen=e['seen'], avg=e['averaged'], nl=e['left'], nr=e['right'], bor=e.get('borrowed'), fit=[e['fit'], pu[n].get('fit')], err=hv.get(s, [0, round(9.5 / e['averaged'] ** .5, 1)])[1], gain=round(e['gain'], 1), sd=round(e['base_sd'], 1))
            if s in second: c = second[s]; t['cast'] = [c['wider_by'], round(100 * c['wide'] / (c['wide'] + c['narrow']))]
            if greek: t['greek'] = 1; t['cut'] = json.load(open('research/greek_versions.json')).get(s, {}).get('punches', 1)
            copy = 'greek' if greek else 'top' if (n.endswith('.sc') or n in ('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'nine.alt', 'zero') or not by['si'].get(s)) and by['top'].get(s) else 'si'; v = [(copy, i) for i in by[copy][s]] + ([('rome', i) for i in by['rome'][s]] if s in RARE else [])
            v = [v[j] for j in sorted(rng.choice(len(v), min(10, len(v)), replace=False))]; t['pages'] = []; L = -200 if n in ('tur',) else 0
            for j, (copy, i) in enumerate(v):
                off = 0 if g.width else 400                                  # a mark has no width and stands over the letter to its left: show both
                k = i['s'] / 1000; X = i['x'] + i['dx'] * i['s'] / 84 - m['left'] * k; Y = i['base'] + i['dy'] * i['s'] / 84 - m['base'] * k * 0; jobs[copy, i['page']].append(((n, j), X - off * k, Y, k, g.width or off)); t['pages'].append(f"Rome {i['page']}" if copy == 'rome' else i['page'] if copy in ('si', 'greek') or i['page'] < 1000 else (i['page'] - 1000) // 50)
        T[n] = t
    with ProcessPoolExecutor(4) as ex: C = dict(x for r in ex.map(crop, [(c, p, v) for (c, p), v in sorted(jobs.items())]) for x in r)
    for n, t in T.items():
        if t.get('pages'): cv2.imwrite(f'{WEB}/img/seen/{t["file"]}.webp', np.hstack([C[n, j] for j in range(len(t['pages']))]), [cv2.IMWRITE_WEBP_QUALITY, 72])
    dump('evidence', T); return T


def john():
    import john as J
    os.system('python3 tools/measure/john.py > /dev/null'); P = J.P; m = json.load(open(f'work/seg/si_{P:04d}.json')); lines = json.load(open('work/john.json')); x0, x1, y0, y1 = 1600, 2760, 940, 3700
    ink = np.load(f'work/seg/si_{P:04d}.npz')['ink'][y0:y1, x0:x1].astype(np.float32) / 255 * 1.2; a = (np.clip((ink - .12) / .88, 0, 1) * 255).astype(np.uint8); rgba = np.zeros((*a.shape, 4), np.uint8); rgba[..., 3] = a; rgba[..., 2] = 255; rgba[..., 1] = 40; rgba[..., 0] = 24
    cv2.imwrite(f'{WEB}/img/john-ink.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, 70]); cv2.imwrite(f'{WEB}/img/john-photo.jpg', cv2.imread(f'scans/si/{P:04d}.jpg')[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 72])
    k = (m['lines'][31]['y'] - m['lines'][1]['y']) / 30; dump('john', dict(w=x1 - x0, h=y1 - y0, size=round(k, 2), lines=[[[w['t'].replace('q;', '\ue8bf'), round(w['x'] - x0, 1), round(w['y'] - y0, 1)] for w in l] for l in lines]))


def athens():
    """The one semicolon of the Latin, Acts 17, straight from the scan."""
    m = json.load(open('work/seg/si_0324.json')); im = cv2.imread('scans/si/0324.jpg'); h, w = im.shape[:2]; im = cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1), (w, h), flags=cv2.INTER_CUBIC)
    cv2.imwrite(f'{WEB}/img/athens.webp', im[2278:2388, 1650:2560], [cv2.IMWRITE_WEBP_QUALITY, 82])


def level(p):
    """A scan turned level, in the coordinates of work/seg."""
    m = json.load(open(f'work/seg/si_{p:04d}.json')); im = cv2.imread(f'scans/si/{p:04d}.jpg'); h, w = im.shape[:2]
    return cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def making(P=501, LINE=33, N=7):
    """Pictures and numbers for the making-of page: one word on its way from photograph to outline, and the finds."""
    from castings import split
    I = pickle.load(open('work/reg.pkl', 'rb')); M = json.load(open('research/metrics.json'))['sorts']; save = lambda n, a, q=82: cv2.imwrite(f'{WEB}/img/{n}.webp', a, [cv2.IMWRITE_WEBP_QUALITY, q]); count = defaultdict(int)
    for i in I: count[i['sort']] += 1
    at = lambda i: (i['x'] + i['dx'] * i['s'] / 84 - M[i['sort']]['left'] * i['s'] / 1000, i['base'] + i['dy'] * i['s'] / 84)
    # the word: photograph, ink, shapes with their places in thousandths of the type size
    v = sorted((i for i in I if i['page'] == P and i['line'] == LINE and i['x'] > 1200), key=lambda i: i['x'])[:N]; k = float(np.median([i['s'] for i in v])) / 1000; x0, y0 = at(v[0])[0], float(np.median([at(i)[1] for i in v])); box = [-70, -780, 2570, 1040]; z = 1160 / box[2]; blob = {b[0]: b[1:5] for b in json.load(open(f'work/seg/si_{P:04d}.json'))['blobs']}
    T = np.float32([[k / z, 0, x0 + box[0] * k], [0, k / z, y0 + box[1] * k]]); warp = lambda a: cv2.warpAffine(a, T, (int(box[2] * z), int(box[3] * z)), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    save('word-photo', warp(level(P))); a = np.clip((warp(np.load(f'work/seg/si_{P:04d}.npz')['ink'].astype(np.float32) / 255 * 1.2) - .12) / .88, 0, 1); r = np.zeros((*a.shape, 4), np.uint8); r[..., 3] = a * 255; r[..., 2] = 255; r[..., 1] = 40; r[..., 0] = 24; save('word-ink', r)
    word = dict(box=box, scan=P, px=round(k * 1000), shapes=[dict(g=SORT[i['sort']][0], n=count[i['sort']], x=round((at(i)[0] - x0) / k, 1), box=[[round(float(t), 1) for t in ((b[0] - x0) / k, (b[1] - y0) / k, b[2] / k, b[3] / k)] for b in map(blob.get, i['ids'])]) for i in v])
    # f followed by i, ten places in the book
    L = defaultdict(list); rng = np.random.default_rng(1516); [L[i['page'], i['line']].append(i) for i in I]; fi = []; off = defaultdict(list)
    for w in L.values():
        w.sort(key=lambda i: i['x'])
        for a, b in zip(w, w[1:]):
            if a['sort'] in ('f', 'longs', 'f_f') and b['sort'] == 'i' and b['x'] - a['right'] < 9 and min(a.get('q', 0), b.get('q', 0)) > .85:
                off[a['sort']].append(((at(b)[0] - at(a)[0]) / a['s'] * 1000) - M[a['sort']]['left'] - M[a['sort']]['right'])
                if a['sort'] == 'f' and min(a['q'], b['q']) > .95: fi.append(a)
    pick = [fi[j] for j in sorted(rng.choice(len(fi), 10, replace=False))]; save('fi', np.hstack([crop(('si', i['page'], [(0, *at(i), i['s'] / 1000, 440)]))[0][1] for i in pick]), 76); fit = {s: [len(o), round(float(np.median(o)), 1)] for s, o in off.items()}
    # Quod si, three times; the colon of a running head; three page numbers in a row
    cut = lambda p, x, y, w, h: level(p)[y:y + h, x:x + w]
    save('quod', np.vstack([cut(p, x - 26, y - 78, 620, 112) for p, x, y in ((57, 1443, 1386), (375, 1197, 3469), (485, 1899, 1010))])); H = heads(I); save('head', np.hstack([level(p)[b - 92:b + 38, x - 330:x + 40] for p, x, b in H])); save('folios', np.hstack([cut(*f) for f in FOLIO]))
    # S: how far the next letter stands off; mixes of the case per ten pages
    n, w = split()['S']; mid = np.median([e for _, e in n]); h, _ = np.histogram([e - mid for _, e in n + w], bins=np.arange(-30, 61, 3)); C = json.load(open('research/cases.json')); B = np.arange(7, 587, 10)
    mix = {t: [[int(sum(q[0] for q in v[a:a + 10])), int(sum(q[1] for q in v[a:a + 10]))] for a in B] for t, v in C['series'].items()}
    dump('making', dict(word=word, fit=fit, s=h.tolist(), s0=-30, sw=3, wide=[len(w), len(n) + len(w)], mix=mix, first=7, step=10, paul=[357, 516], found=C['scans']))


GREEK = {'a': 'ά ὰ ᾶ ἀ ἁ alpha', 'e': 'έ ὲ - ἐ ἑ epsilon', 'h': 'ή ὴ ῆ - ἡ eta', 'i': 'ί ὶ ῖ ἰ ἱ iota', 'o': 'ό ὸ - ὀ ὁ omicron', 'u': 'ύ ὺ ῦ - ὑ upsilon', 'w': 'ώ ὼ ῶ - ὡ omega'}


def greek(most=450):
    """The dot clouds: where each accent stands, seen from the middle of its letter; the averages of all versions; the mix of versions through the book.
    Dots are packed as three bytes each: x and y from the middle of the field, and the punch (0: in no clump)."""
    import base64
    from accents import parts
    V = json.load(open('research/greek_versions.json')); Z = np.load('work/greek_off.npz'); G = json.load(open('research/greek_cases.json')); u = U / AOS; rng = np.random.default_rng(5); shutil.rmtree(f'{WEB}/img/greek', ignore_errors=True); os.makedirs(f'{WEB}/img/greek'); cells = []
    def average(name, file):
        a = np.load(f'work/avg/{file}.npz')['med']; ys, xs = np.nonzero(parts(a)[1][0] * (a > .5)); cx, cy = xs.mean(), ys.mean(); ys, xs = np.nonzero(a > .06); x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, max(ys.min() - 6, 0), ys.max() + 7; x0 = max(x0, 0)
        r = np.zeros((*a[y0:y1, x0:x1].shape, 4), np.uint8); r[..., 3] = np.clip(a[y0:y1, x0:x1], 0, 1) * 255; r[..., 2] = 255; r[..., 1] = 40; r[..., 0] = 24; cv2.imwrite(f'{WEB}/img/greek/{name}.webp', cv2.resize(r, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 84])
        return [round(float(t), 1) for t in ((x0 - cx) * u, (y0 - cy) * u, r.shape[1] * u, r.shape[0] * u)]
    def cloud(s, char, what, O, v, files):
        at = np.array(v['at']); mid = (at.min(0) + at.max(0)) / 2; punch = [1]; new = 1                              # a clump with the letter of an earlier one is the same punch
        for j in range(2, len(at) + 1):
            same = [(l, punch[a - 1]) for a, b, l, _ in v.get('same', []) if b == j]; k = max(same, default=(0, 0)); new += k[0] < .9 and bool(same); punch.append(k[1] if k[0] >= .9 else new if same else 0)
        assert new == v.get('punches', 1), (s, punch); D = O[(np.abs(O[:, :2] - mid) < 110).all(1)]; D = D[np.sort(rng.permutation(len(D))[:most])]; b = np.array([[x - mid[0], y - mid[1], punch[int(k) - 1] if k else 0] for x, y, k in D]).round().astype(np.int8)
        cells.append(dict(id=s, c=char, t=what, mid=mid.round(1).tolist(), out=v['loose'], dots=base64.b64encode(b.tobytes()).decode(), v=[dict(n=n, at=(p - mid).round(1).tolist(), p=q, **(dict(img=average(f'{s}-{j + 1}', files(j))) if files(j) else {})) for j, (n, p, q) in enumerate(zip(v['n'], at, punch))]))
    O = lambda s: Z[s][:, [0, 1, 3]]; file = lambda s: lambda j: (lambda f: f if os.path.exists(f'work/avg/{f}.npz') else None)(f"{s}{f'_{j + 1}' if j else ''}")
    for l, row in GREEK.items():
        *chars, name = row.split()
        for m, mark, c in zip(('acute', 'grave', 'circ', 'smooth', 'rough'), ('acute', 'grave', 'circumflex', 'smooth breathing', 'rough breathing'), chars):
            s = f'{l}_{m}'; cloud(s, c, f'{name}, {mark}', O(s), V[s], file(s)) if s in V and c != '-' else cells.append(None)
    for s, c, t in (('ei_circ', 'εῖ', 'epsilon and iota on one piece, circumflex'), ('t_grave', 'τὸ', 'tau and omicron on one piece, grave'), ('to_grave', 'τὸ', 'tau and omicron, the other piece, grave')): cloud(s, c, t, O(s), V[s], file(s))
    K = json.load(open('research/greek_control.json')); A = np.load('work/control_off.npy'); cells.append(None); cloud('latin_i', 'i', 'the Latin i and its dot, for comparison', np.c_[A, np.ones(len(A))], dict(at=[K['at']], n=[K['n']], loose=0), lambda j: 'i')
    k = [v['punches'] for v in V.values()]; mix = {s: [[int(sum(q[0] for q in v[a:a + 10])), int(sum(q[1] for q in v[a:a + 10]))] for a in range(37, 587, 10)] for s, v in G['series'].items()}
    share = {s: [[int(sum(q[0] for q in v[a:b])), int(sum(q[1] for q in v[a:b]))] for a, b in G['parts']] for s, v in G['series'].items()}
    dump('greek', dict(of=len(k), twice=sum(n > 1 for n in k), punches=sum(k), seen=int(sum(len(Z[s]) for s in V)), cells=cells, first=37, step=10, parts=G['parts'], mix=mix, share=share, prints=G['prints'], letters=G['letters']))


def ink():
    """How Punch was found: what tools/measure/ink.py and link.py measured, made small enough for the page."""
    from punch import HAND
    D = json.load(open('research/ink.json')); L = json.load(open('research/link.json')); C = D['corners'].values(); gain = [round(float(np.mean([c['groups'][g]['gain'] for c in C])), 1) for g in range(8)]; side = {}
    for w in ('outer', 'inner'):
        a = np.hstack([v[:, ~np.isnan(v).any(0)] for v in (np.array([[np.nan if x is None else x for x in g[w]] for g in c['groups']], float) for c in C) if v.size]); side[w] = dict(n=a.shape[1], mid=np.median(a, 1).round(1).tolist(), sharper=int((a[-1] < a[0]).sum()))
    a = np.load('work/link_g.npz')['med']; m = json.load(open('research/metrics.json'))['sorts']['g']; ys, xs = np.nonzero(a > .06); x0, x1, y0, y1 = xs.min() - 6, xs.max() + 7, ys.min() - 6, ys.max() + 7; u = U / AOS      # the g of the prints that have the hairline
    r = np.zeros((y1 - y0, x1 - x0, 4), np.uint8); r[..., 3] = np.clip(a[y0:y1, x0:x1], 0, 1) * 255; r[..., 2] = 255; r[..., 1] = 40; r[..., 0] = 24; cv2.imwrite(f'{WEB}/img/g-joined.webp', r, [cv2.IMWRITE_WEBP_QUALITY, 82]); L['img'] = [round(float(t), 1) for t in (x0 * u - ALEAD * U + m['left'], R.UP * U - y0 * u - m['base'], (x1 - x0) * u, (y1 - y0) * u)]
    dump('ink', dict(gain=gain, corners=side, letters=len(C), again=[[a['rounding'], a['outer'], a['inner']] for a in D['again']], tested=D['again'][-1]['corners'], of=D['again_letters'], by_hand=len(HAND), strokes=[[SORT[t['sort']][0], t['stroke'], *t['light_to_heavy']] for t in D['strokes']], link=L, weights=D['weights'], figure=D['figure']))


def heads(I, n=5):
    """Running heads that end in a colon: page, colon, foot of the capitals; the clearest ones."""
    L = defaultdict(list); [L[i['page'], i['line']].append(i) for i in I if i['sort'] == 'colon' or i['sort'].endswith('.sc')]; out = []
    for (p, _), v in L.items():
        c = [i for i in v if i['sort'] == 'colon']; o = [i for i in v if i['sort'] != 'colon' and c and 0 < c[0]['x'] - i['x'] < 400]
        if c and len(o) > 3: out.append((c[0].get('q', 0), p, int(c[0]['right']), int(round(np.median([i['base'] for i in o])))))
    return sorted(t[1:] for t in sorted(out)[-n:])


FOLIO = ((515, 2330, 300, 240, 110), (516, 555, 271, 240, 110), (517, 2235, 373, 240, 110))


def stack(sort='g', steps=(1, 3, 10, 30, 100, 360)):
    """What averaging does: the median of 1, 3, 10 ... impressions of one letter, taken in random order."""
    from average import grab
    I = [i for i in pickle.load(open('work/reg.pkl', 'rb')) if i['sort'] == sort and i.get('q', 0) > .9]; rng = np.random.default_rng(4); pg = defaultdict(list); m = json.load(open('research/metrics.json'))['sorts'][sort]; os.makedirs(f'{WEB}/img/stack', exist_ok=True)
    pick = list(rng.choice(len(I), max(steps), replace=False)); [pg[I[k]['page']].append((k, I[k])) for k in pick]; S = {}
    with ProcessPoolExecutor(4) as ex: [S.update(r) for r in ex.map(grab, [(q, v, 'si') for q, v in sorted(pg.items())])]
    for n in steps:
        a = np.median(np.stack([S[k] for k in pick[:n]]), axis=0) / 200; H, W = a.shape; r = np.zeros((H, W, 4), np.uint8); r[..., 3] = np.clip((a - .06) / .94, 0, 1) * 255; r[..., 2] = 255; r[..., 1] = 40; r[..., 0] = 24; cv2.imwrite(f'{WEB}/img/stack/{sort}-{n}.webp', r, [cv2.IMWRITE_WEBP_QUALITY, 82])
    u = U / AOS; return dict(sort=sort, steps=list(steps), of=len(I), img=[round(float(-ALEAD * U + m['left']), 1), round(float(R.UP * U - m['base']), 1), round(W * u, 1), round(H * u, 1)])


def study():
    from metrics import load, baselines
    st = stack(); M = json.load(open('research/metrics.json')); I = load(); baselines(I); L = defaultdict(list); S = M['sorts']; gaps = []; res = []
    for i in I:
        if i['sort'] in S: L[i['page'], i['line']].append(i)
    for v in L.values():
        v.sort(key=lambda i: i['x'])
        for a, b in zip(v, v[1:]):
            g = (b['X'] - a['X']) / (a['s'] / 1000) - S[a['sort']]['right'] - S[b['sort']]['left']
            if a['q'] > .9 and b['q'] > .9 and -60 < g < 420 and min(S[a['sort']]['nR'], S[b['sort']]['nL']) > 100: gaps.append(g)
    h, _ = np.histogram(gaps, bins=np.arange(-60, 421, 4)); v = json.load(open('research/variants.json')) if os.path.exists('research/variants.json') else {}
    hv = json.load(open('research/halves.json')); big = [e for n, e in hv.values() if n >= 300]; few = [e for n, e in hv.values() if 25 <= n < 60]
    dump('study', dict(stack=st, err=dict(common=round(float(np.median(big)), 1), rare=round(float(np.median(few)), 1), sorts=hv), gaps=h.tolist(), gap0=-60, gapw=4, pairs=M['pairs'], types=M['pair_types'], resid=M['median_abs'], space=M['space'], letterspace=M['letterspace'], strokes=[[s[1], s[2]] for s in json.load(open('research/hyphens.json'))['strokes']], hyphens=json.load(open('research/hyphens.json'))['count'], total=sum(1 for i in I), scans=len({i['page'] for i in I})))
    print(len(gaps), 'gaps', M['space'])


if __name__ == '__main__':
    os.makedirs(f'{WEB}/data', exist_ok=True); os.makedirs(f'{WEB}/img', exist_ok=True); f = [font(c) for c in CUTS][0]; what = sys.argv[1:] or ['evidence', 'john', 'athens', 'making', 'study', 'greek', 'ink']      # web_data.py evidence: only that part
    for w in what: evidence(f) if w == 'evidence' else globals()[w]()
    os.system(f'du -sh {WEB}/data {WEB}/img/*; ls {WEB}/img/avg | wc -l')
