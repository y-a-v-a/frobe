"""Everything the web pages need, as plain scripts and images (scripts, not JSON, so the pages also work when opened straight from disk).
web/data/font.js      outlines and metrics from the UFO, the built OTF as base64
web/data/evidence.js  per glyph: counts, bearings, where its average impression and samples sit
web/data/study.js     distributions behind the findings
web/data/john.js      folio 192 set with the font;  web/img/john-*.{webp,jpg}
web/img/avg/*.webp    median impressions;  web/img/seen/*.webp  ten impressions of each sort, picked at random, straight from the scans
"""
import json, os, pickle, shutil, numpy as np, cv2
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
U = 1000 / 84; WEB = 'web'


def files(names):
    """Distinct file names on case-insensitive disks too (H -> H_, h -> h), by the UFO rule."""
    seen = set(); out = {}
    for n in names: f = userNameToFileName(n, seen); seen.add(f.lower()); out[n] = f
    return out


def crop(a):
    """Colour crops from the scan, one em tall and as wide as the sort's window, baseline level."""
    copy, p, items = a
    m = json.load(open(f'work/seg/{copy}_{p:04d}.json')); im = cv2.imread(f'scans/{copy}/{p:04d}.jpg'); h, w = im.shape[:2]
    if copy == 'rome': im = cv2.resize(im, None, fx=ROME, fy=ROME, interpolation=cv2.INTER_CUBIC); h, w = im.shape[:2]
    if m.get('angle'): im = cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    out = []
    for key, x, y, k, wid in items:                                           # x: glyph origin, y: baseline, k: px per unit
        z = .144; M = np.float32([[k / z, 0, x - 60 * k], [0, k / z, y - 760 * k]]); W = int((wid + 120) * z)
        out.append((key, cv2.warpAffine(im, M, (W, int(1100 * z)), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)))
    return out


def evidence(f):
    hv = json.load(open('research/halves.json')); ev = json.load(open('research/evidence.json')); M = json.load(open('research/metrics.json'))['sorts']; second = json.load(open('research/castings.json')); fn = files(f.glyphOrder); back = {v[0]: k for k, v in SORT.items()}; T = {}; rng = np.random.default_rng(1516); jobs = defaultdict(list)
    for d in ('avg', 'seen'): shutil.rmtree(f'{WEB}/img/{d}', ignore_errors=True); os.makedirs(f'{WEB}/img/{d}')
    I = {'si': pickle.load(open('work/reg.pkl', 'rb')), 'top': pickle.load(open('work/reg_top.pkl', 'rb')), 'rome': pickle.load(open('work/reg_rome.pkl', 'rb'))}; by = {c: defaultdict(list) for c in I}
    for c in I:
        for i in I[c]:
            if i.get('q', 0) > .8: by[c][i['sort']].append(i)
    for n in f.glyphOrder:
        e = ev.get(n, {}); g = f[n]; t = dict(s=e.get('status') == 'attested', note=e.get('note', ''))
        if t['s'] and n != 'space':
            s = back[n]; m = M[s]; z = np.load(f'work/avg/{s.replace("~", "_tilde").replace("^", "_hook").replace("`", "_grave")}.npz'); a = z['med']; H, W = a.shape
            ys, xs = np.nonzero(a > .06); x0, x1, y0, y1 = max(xs.min() - 6, 0), min(xs.max() + 7, W), max(ys.min() - 6, 0), min(ys.max() + 7, H)
            rgba = np.zeros((y1 - y0, x1 - x0, 4), np.uint8); rgba[..., 3] = np.clip(a[y0:y1, x0:x1], 0, 1) * 255; rgba[..., 2] = 255; rgba[..., 1] = 40; rgba[..., 0] = 24   # red ink on nothing
            cv2.imwrite(f'{WEB}/img/avg/{fn[n]}.webp', cv2.resize(rgba, None, fx=.75, fy=.75, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 82])
            u = U / AOS; t.update(img=[round(float((x0 - .0) * u - ALEAD * U + m['left']), 1), round(float(R.UP * U - y0 * u - m['base']), 1), round(float((x1 - x0) * u), 1), round(float((y1 - y0) * u), 1)], file=fn[n], seen=e['seen'], avg=e['averaged'], nl=e['left'], nr=e['right'], bor=e.get('borrowed'), fit=e['fit'], err=hv.get(s, [0, round(9.5 / e['averaged'] ** .5, 1)])[1], gain=round(e['gain'], 1), sd=round(e['base_sd'], 1))
            if s in second: c = second[s]; t['cast'] = [c['wider_by'], round(100 * c['wide'] / (c['wide'] + c['narrow']))]
            copy = 'top' if (n.endswith('.sc') or n in ('one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'nine.alt', 'zero') or not by['si'].get(s)) and by['top'].get(s) else 'si'; v = [(copy, i) for i in by[copy][s]] + ([('rome', i) for i in by['rome'][s]] if s in RARE else [])
            v = [v[j] for j in sorted(rng.choice(len(v), min(10, len(v)), replace=False))]; t['pages'] = []; L = -200 if n in ('tur',) else 0
            for j, (copy, i) in enumerate(v):
                k = i['s'] / 1000; X = i['x'] + i['dx'] * i['s'] / 84 - m['left'] * k; Y = i['base'] + i['dy'] * i['s'] / 84 - m['base'] * k * 0; jobs[copy, i['page']].append(((n, j), X, Y, k, g.width)); t['pages'].append(f"Rome {i['page']}" if copy == 'rome' else i['page'] if copy == 'si' or i['page'] < 1000 else (i['page'] - 1000) // 50)
        T[n] = t
    with ProcessPoolExecutor(4) as ex: C = dict(x for r in ex.map(crop, [(c, p, v) for (c, p), v in sorted(jobs.items())]) for x in r)
    for n, t in T.items():
        if t.get('pages'): cv2.imwrite(f'{WEB}/img/seen/{t["file"]}.webp', np.hstack([C[n, j] for j in range(len(t['pages']))]), [cv2.IMWRITE_WEBP_QUALITY, 72])
    dump('evidence', T); return T


def john():
    import john as J
    os.system('python3 tools/john.py > /dev/null'); P = J.P; m = json.load(open(f'work/seg/si_{P:04d}.json')); lines = json.load(open('work/john.json')); x0, x1, y0, y1 = 1600, 2760, 940, 3700
    ink = np.load(f'work/seg/si_{P:04d}.npz')['ink'][y0:y1, x0:x1].astype(np.float32) / 255 * 1.2; a = (np.clip((ink - .12) / .88, 0, 1) * 255).astype(np.uint8); rgba = np.zeros((*a.shape, 4), np.uint8); rgba[..., 3] = a; rgba[..., 2] = 255; rgba[..., 1] = 40; rgba[..., 0] = 24
    cv2.imwrite(f'{WEB}/img/john-ink.webp', rgba, [cv2.IMWRITE_WEBP_QUALITY, 70]); cv2.imwrite(f'{WEB}/img/john-photo.jpg', cv2.imread(f'scans/si/{P:04d}.jpg')[y0:y1, x0:x1], [cv2.IMWRITE_JPEG_QUALITY, 72])
    k = (m['lines'][31]['y'] - m['lines'][1]['y']) / 30; dump('john', dict(w=x1 - x0, h=y1 - y0, size=round(k, 2), lines=[[[w['t'].replace('q;', '\ue8bf'), round(w['x'] - x0, 1), round(w['y'] - y0, 1)] for w in l] for l in lines]))


def athens():
    """The one semicolon of the Latin, Acts 17, straight from the scan."""
    m = json.load(open('work/seg/si_0324.json')); im = cv2.imread('scans/si/0324.jpg'); h, w = im.shape[:2]; im = cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1), (w, h), flags=cv2.INTER_CUBIC)
    cv2.imwrite(f'{WEB}/img/athens.webp', im[2278:2388, 1650:2560], [cv2.IMWRITE_WEBP_QUALITY, 82])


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
    os.makedirs(f'{WEB}/data', exist_ok=True); os.makedirs(f'{WEB}/img', exist_ok=True); f = font(); T = evidence(f); john(); athens(); study()
    print(len(T), 'glyphs'); os.system(f'du -sh {WEB}/data {WEB}/img/*; ls {WEB}/img/avg | wc -l')
