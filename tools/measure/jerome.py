"""Does the font also fit another book from the same press? The opening of Erasmus's life of Jerome (Froben, 1516), 1280 px wide.
usage: jerome.py image.jpg [left right baseline pitch]     (image: Erasmus_hieronymus.jpg on Wikimedia Commons, 1280 px)
Ten lines, typed by hand. Each word is placed where it correlates best; nothing inside a word is moved."""
import sys, numpy as np, cv2, uharfbuzz as hb
from PIL import Image, ImageDraw
from fontTools.ttLib import TTFont
sys.path[:0] = ['tools/measure', 'tools/draw']
from pages import load_ink
LINES = '''ſententia , ut pium & officioſum eſſe ducerent , in commodum
publicum , apte confictis narrationibus abuti : nempe uel ad
uitam recte pieq; inſtituendam , uel ad erigendos & inflammandos
ad honeſti ſtudium ceſſantium animos,uel ad fulciendam quorundam
imbecillitatem,uel ad territandos impios,quos neq; ratio corrigit , neq;
mouet charitas,uel ad illuſtrandam miraculis ſanctorum hominum glo
riam. Atq; hoc fuci genus,nec Platoni diſplicuit,nec Origeni , nec horũ
dogma ſecutis.Certe obĳcit hoc Hieronymus Ruffino,atq; hic uiciſſim
in Hieronymum regerit,malens alterum eodem conſpurcare luto, q~; in
ſe coniectum lutum abſtergere.Eſt quidem mira quædam uulgi credu-'''.replace('q~;', '\ue8bf\u0303').replace('q;', '\ue8bf').split('\n')
B = hb.Blob.from_file_path('fonts/Frobe-Regular.otf'); F = hb.Font(hb.Face(B)); GS = TTFont('fonts/Frobe-Regular.otf').getGlyphSet()


def word(t, size, z=4):
    """Rendered word (0..1), its left margin and baseline row."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(F, b); k = size * z / 1000; W = int(sum(p.x_advance for p in b.glyph_positions) * k) + 24 * z; H = int(1.3 * size * z)
    im = np.zeros((H, W), np.uint8); x = 12 * z; y0 = int(.9 * size * z)
    from fontTools.pens.basePen import BasePen
    class P(BasePen):
        def __init__(s): super().__init__(GS); s.c = []; s.p = []
        def _moveTo(s, p): s.p = [p]
        def _lineTo(s, p): s.p.append(p)
        def _curveToOne(s, a, b, c): q = s.p[-1]; s.p += [tuple((1 - t) ** 3 * q[i] + 3 * (1 - t) ** 2 * t * a[i] + 3 * (1 - t) * t * t * b[i] + t ** 3 * c[i] for i in (0, 1)) for t in np.linspace(.125, 1, 8)]
        def _closePath(s): s.c.append(s.p)
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        q = P(); GS[F.glyph_to_string(i.codepoint)].draw(q)
        if q.c: cv2.fillPoly(im, [np.int32(np.round([(x + (u + p.x_offset) * k, y0 - (v + p.y_offset) * k) for u, v in c])) for c in q.c], 255)
        x += p.x_advance * k
    return cv2.resize(im, (W // z, H // z), interpolation=cv2.INTER_AREA).astype(np.float32) / 255, 12, y0 / z


if __name__ == '__main__':
    ink = np.clip(load_ink(sys.argv[1]), 0, 1); print(ink.shape)
    x0, x1, y0, pitch = map(float, sys.argv[2:6] or (206, 1005, 527.5, 34.35))   # left and right edge, first baseline, line pitch in pixels; the first two lines stand beside the initial
    can = np.zeros_like(ink); q = []; inside = [0, 0]
    for n, l in enumerate(LINES):
        first = x = x0 + (78 if n < 2 else 0); base = y0 + n * pitch; ws = l.split(' ')
        for w in ws:
            best = (-1,); m, l0, b0 = word(w, pitch); g = cv2.GaussianBlur(m, (0, 0), .6)
            ya, yb = int(base - b0 - 5), int(base - b0 + 5) + m.shape[0]; xa, xb = int(max(x - l0 - (.35 if x == first else .1) * pitch, 0)), int(x - l0 + (.9 if x > first else .35) * pitch) + m.shape[1]
            r = cv2.matchTemplate(ink[ya:yb, xa:xb], g, cv2.TM_CCOEFF_NORMED); _, s, _, (dx, dy) = cv2.minMaxLoc(r); X, Y = xa + dx, ya + dy
            can[Y:Y + m.shape[0], X:X + m.shape[1]] = np.maximum(can[Y:Y + m.shape[0], X:X + m.shape[1]], m[:can.shape[0] - Y, :can.shape[1] - X]); q.append((round(s, 2), w)); x = X + m.shape[1] - 12 + .0 * pitch; base = .7 * base + .3 * (Y + b0)
    print('words', len(q), 'median correlation', np.median([s for s, _ in q]), sorted(q)[:8]); a = can > .5; b = ink > .5; r = slice(int(y0 - pitch * .75), int(y0 + (len(LINES) - .7) * pitch)), slice(int(x0) - 6, int(x1) + 6)
    k = np.ones((3, 3), np.uint8); print('font on ink', round(float((a & (cv2.dilate(b.astype(np.uint8), k) > 0))[r].sum() / a[r].sum()), 3), ' ink covered', round(float((b & (cv2.dilate(a.astype(np.uint8), k) > 0))[r].sum() / b[r].sum()), 3), '(1 px tolerance)')
    for name, m, c in (('ink', ink, (24, 40, 255)), ('font', can, (230, 180, 0))):                                  # two transparent layers for web/making.html
        m = cv2.resize(m[r], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC); m = np.clip((m - .12) / .88, 0, 1); o = np.zeros((*m.shape, 4), np.uint8); o[..., :3] = c; o[..., 3] = (m * 255).astype(np.uint8)
        cv2.imwrite(f'web/img/jerome-{name}.webp', o, [cv2.IMWRITE_WEBP_QUALITY, 78]); print(m.shape)
