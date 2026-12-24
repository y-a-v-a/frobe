"""Held-out test. The opening of John (folio 192, scan 224) was never used to make the font. Its Latin column is typed here by hand,
line for line, set with the finished font and laid over the scan. Per word only the start is fitted; the rest follows from the font.
Writes web/data/john.json, web/img/john.webp, work/john.png."""
import json, os, numpy as np, cv2, uharfbuzz as hb
from verify import flat
from fontTools.ttLib import TTFont
P = 224
TEXT = """N principio erat uerbum,
& uerbum erat apud deũ,
& deus erat uerbum. Hoc
erat in principio apud de-
um.Omnia per ipſum facta ſunt,& ſi/
ne ipſo factum eſt  nihil,quod  factum
eſt. In ipſo uita erat,& uita erat lux ho
minum,& lux in tenebris lucet, & tene-
bræ eam non comp̃henderunt.Fuit ho
mo miſſus a deo,cui nomen erat Ioan-
nes.Hic uenit in teſtimonium,ut  teſti/
monium perhiberet de lumine, ut oẽs
crederent per illũ.Non erat ille lux, ſed
ut teſtimonium perhiberet de lumine.
Erat lux uera , quæ illuminat oẽm ho-
minem uenientem in hunc mundũ. In
mundo erat,& mundus  per ipſum  fa/
ctus eſt,& mundus eũ nõ cognouit. In
propria uenit,& ſui eum nõ receperũt.
Quotquot aũt receperunt eũ,dedit eis
poteſtatẽ filios dei fieri  his qui  credũt
in nomine eius . Qui non ex ſanguini/
bus, neq; ex uoluntate carnis , neq; ex
uoluntate uiri.ſed ex deo nati  ſunt . Et
uerbum caro factũ  eſt, & habitauit in
nobis,& uidimus gloriã eius gloriã ue-
lut unigeniti a patre,plenum  gratiæ &
ueritatis.Ioannes teſtimonium perhi/
bet de ipſo,& clamauit dicẽs . Hic erat
de quo dicebã , qui poſt  me uenturus
eſt,prior me cœpit  eſſe, quia prior me
erat.""".split('\n')


def shaper():
    f = hb.Font(hb.Face(hb.Blob.from_file_path('fonts/Frobe-Regular.otf'))); names = TTFont('fonts/Frobe-Regular.otf').getGlyphOrder()
    def shape(t, feat={}):
        b = hb.Buffer(); b.add_str(t.replace('q;', '\ue8bf')); b.guess_segment_properties(); hb.shape(f, b, feat); x = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions): out.append([names[i.codepoint], x + p.x_offset]); x += p.x_advance
        return out, x
    return shape


if __name__ == '__main__':
    m = json.load(open(f'work/seg/si_{P:04d}.json')); z = np.load(f'work/seg/si_{P:04d}.npz'); ink = z['ink'].astype(np.float32) / 255 * 1.2; H, W = ink.shape
    shape = shaper(); gs = TTFont('fonts/Frobe-Regular.otf').getGlyphSet(); C = {}; L = m['lines'][1:]; k = (L[30]['y'] - L[0]['y']) / 30 / 1000; print('px per em %.2f' % (k * 1000), 'lines', len(L), 'typed', len(TEXT))
    L[31]['fit'] = dict(L[30]['fit'], c=L[30]['fit']['c'][:-1] + [L[30]['fit']['c'][-1] + 1000 * k])
    from pages import eval_line
    def poly(run, x0, base, zoom):
        out = []
        for n, x in run:
            if n not in C: C[n] = flat(gs, n)
            for q in C[n]: out.append(np.round((np.stack([x0 + (q[:, 0] + x) * k, base(x0 + (q[:, 0] + x) * k) - q[:, 1] * k], 1) + .5) * zoom * 16).astype(np.int32))
        return out
    def render(run, x0, base, box, zoom=1):
        a, b, c, d = box; can = np.zeros(((d - b) * zoom, (c - a) * zoom), np.uint8); pl = [p - np.array([a, b]) * zoom * 16 for p in poly(run, x0, base, zoom)]; cv2.fillPoly(can, pl, 255, cv2.LINE_AA, 4); return can.astype(np.float32) / 255
    lines = []; errs = []; allp = []
    ys = [l['y'] for l in L]
    first = [min(b[1] for b in m['blobs'] if b[6] == j + 1 and b[5] > 120 and b[1] > (1975 if j < 4 else 1630)) for j in range(len(L))]
    for t, j in zip(TEXT, range(len(L))):
        l = L[j]; base = lambda x, fit=l['fit']: eval_line(fit, x); words = []; x = float(first[j]); pos = x - 15 * k; gap0 = True
        for w in [w for w in t.split(' ')]:
            if not w: pos += 139.5 * k; continue
            run, adv = shape(w); r = range(-14, 15) if gap0 else range(-7, 11); best = (-1e9, 0); y = float(base(pos)); box = lambda s: (int(pos + s - 12), int(y - 78), int(pos + s + adv * k + 24), int(y + 34))
            for s in r:
                b = box(s); R = render(run, pos + s, base, b); I = np.clip(ink[b[1]:b[3], b[0]:b[2]], 0, 1); R = R[:I.shape[0], :I.shape[1]]; q = float((I * R).sum() - .5 * (R * (1 - I)).sum()); best = max(best, (q, s))
            s0 = best[1]
            for s in np.arange(s0 - 1, s0 + 1.01, .2):
                b = box(s0); R = render(run, pos + s, base, b); I = np.clip(ink[b[1]:b[3], b[0]:b[2]], 0, 1); R = R[:I.shape[0], :I.shape[1]]; q = float((I * R).sum() - .5 * (R * (1 - I)).sum()); best = max(best, (q, s))
            words.append(dict(t=w, x=round(pos + best[1], 1), y=round(float(base(pos + best[1])), 1), g=run)); allp += poly(run, pos + best[1], base, 2); pos = pos + best[1] + adv * k + 139.5 * k; gap0 = False
        lines.append(words)
    can = np.zeros((H * 2, W * 2), np.uint8)
    for w in [w for l in lines for w in l]:
        t = np.zeros_like(can[:260, :]); y0 = int(w['y'] * 2 - 180); base = lambda x, j=None: np.full_like(np.asarray(x, float), w['y']); cv2.fillPoly(t, [p - np.array([0, y0 * 16]) for p in poly(w['g'], w['x'], base, 2)], 255, cv2.LINE_AA, 4); can[y0:y0 + 260] = np.maximum(can[y0:y0 + 260], t)
    g = cv2.resize(can, (W, H), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; s = np.clip(ink, 0, 1); x0, x1 = 1635, 2740; y0, y1 = int(ys[0] - 90), int(ys[len(TEXT) - 1] + 50)
    a, b = s[y0:y1, x0:x1], g[y0:y1, x0:x1]; near = cv2.dilate(b, np.ones((5, 5))); print('font ink that falls on printed ink: %.3f' % ((a * b).sum() / b.sum()), ' printed ink covered (2 px tolerance): %.3f' % ((a * near).sum() / a.sum()))
    cv2.imwrite('work/john.png', (np.stack([1 - s, 1 - s, 1 - g], 2) * 255).astype(np.uint8)[int(ys[0] - 100):int(ys[len(TEXT) - 1] + 60), 1600:2760]); json.dump(lines, open('work/john.json', 'w'))
