"""Set the book with the font and compare. Every recognised letter of a page is replaced by the glyph from the built font:
word by word, only the start of each word is taken from the scan, everything inside follows from the font's advance widths.
usage: [CUT=Punch] verify.py [page ...]   prints position errors; writes work/verify_<cut>_<page>.png (scan red, font cyan, both black)
"""
import json, pickle, sys, numpy as np, cv2
from collections import defaultdict
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from sorts import SORT
import register as R
from metrics import load, baselines
from cut import CUT
U = 1000 / 84


def flat(gs, n, k=12):
    p = DecomposingRecordingPen(gs); gs[n].draw(p); out = []; cur = None; pts = []
    for op, a in p.value:
        if op == 'moveTo': pts = [a[0]]; cur = np.array(a[0], float)
        elif op == 'lineTo': pts.append(a[0]); cur = np.array(a[0], float)
        elif op == 'curveTo':
            b, c, d = [np.array(q, float) for q in a]; t = np.linspace(0, 1, k + 1)[1:, None]; pts += list(map(tuple, (1 - t) ** 3 * cur + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d)); cur = d
        elif op in ('closePath', 'endPath'): out.append(np.array(pts, float))
    return out


def words(I, page, gap=9.):
    """Lines of the page as lists of words; a word is a run of sorts standing body to body."""
    L = defaultdict(list)
    for i in I:
        if i['page'] == page: L[i['line']].append(i)
    out = []
    for ln, v in sorted(L.items()):
        v.sort(key=lambda i: i['x']); w = [v[0]]
        for a, b in zip(v[:-1], v[1:]):
            if (b['x'] - a['right']) * 84 / a['s'] < gap: w.append(b)
            else: out.append(w); w = [b]
        out.append(w)
    return out


def main(pages):
    I = [i for i in load() if i['sort'] in SORT]; baselines(I); f = TTFont(f'fonts/Frobe-{CUT}.otf'); gs = f.getGlyphSet(); hm = f['hmtx']; M = json.load(open('research/metrics.json'))['sorts']; shape = {}; err = []; per = defaultdict(list)
    for p in pages:
        ink, lab = R.page(p); H, W = ink.shape; z = 3; can = np.zeros((H * z // 1, W * z // 1), np.uint8) if len(pages) < 6 else None
        for w in words(I, p):
            k = w[0]['s'] / 1000; pen = [0.]; xs = []; 
            for i in w: xs.append(pen[-1] + 0.); pen.append(pen[-1] + hm[SORT[i['sort']][0]][0])
            seen = np.array([i['X'] / k - M[i['sort']]['left'] for i in w]); d = seen - np.array(xs); o = np.median(d); e = d - o
            if len(w) > 2:
                err += list(e); [per[i['sort']].append(q) for i, q in zip(w, e)]
            if can is not None:
                for i, x in zip(w, xs):
                    n = SORT[i['sort']][0]
                    if n not in shape: shape[n] = flat(gs, n)
                    ps = [np.round((np.stack([(q[:, 0] + x + o) * k, i['by'] - q[:, 1] * k], 1) + .5) * z * 16).astype(np.int32) for q in shape[n]]; cv2.fillPoly(can, ps, 255, cv2.LINE_AA, 4)
        if can is not None:
            g = cv2.resize(can, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; s = np.clip(ink, 0, 1); out = np.stack([1 - s, 1 - s, 1 - g], 2)  # BGR: scan removes blue+green -> red; font removes red -> cyan
            cv2.imwrite(f'work/verify_{CUT}_{p}.png', (out * 255).astype(np.uint8)); hit = (np.minimum(s, g)).sum() / np.maximum(s, g).sum(); print(p, 'ink overlap', round(float(hit), 3))
    err = np.array(err); print(len(err), 'letters; median |error| %.1f units, 90 %% within %.1f, bias %.2f' % (np.median(np.abs(err)), np.percentile(np.abs(err), 90), err.mean()))
    return per


if __name__ == '__main__': main([int(a) for a in sys.argv[1:]] or [8, 14, 34, 190, 262])
