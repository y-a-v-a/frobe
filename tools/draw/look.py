"""Contact sheet for checking the Punch by eye: its outline and points over the edge of OG (red). Positions are font units, as in HAND of punch.py.
usage: look.py out.png scale bottom top name,name,.. [name,name,..]   (one row per list)"""
import sys, numpy as np, cv2, ufoLib2
from fontTools.pens.recordingPen import DecomposingRecordingPen
from cut import ufo


def shapes(f, n, k=14):
    p = DecomposingRecordingPen(f); f[n].draw(p); out = []; t = np.linspace(0, 1, k + 1)[1:, None]; pts = []
    for op, a in p.value:
        if op == 'moveTo': pts = [a[0]]; c = np.array(a[0], float)
        elif op == 'lineTo': pts.append(a[0]); c = np.array(a[0], float)
        elif op == 'curveTo': b, d, e = (np.array(q, float) for q in a); pts += list((1 - t) ** 3 * c + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * d + t ** 3 * e); c = e
        elif op == 'closePath': out.append(np.array(pts, float))
    return out


def tile(P, O, n, z, y0, y1):
    A, B = shapes(P, n), shapes(O, n); xs = np.concatenate([q[:, 0] for q in A + B]); x0, x1 = xs.min() - 22, xs.max() + 22; W, H = int((x1 - x0) * z), int((y1 - y0) * z); im = np.full((H, W, 3), 255, np.uint8)
    f = lambda q: np.round(np.stack([(np.asarray(q)[..., 0] - x0) * z, (y1 - np.asarray(q)[..., 1]) * z], -1) * 16).astype(np.int32); at = lambda x, y: (int((x - x0) * z), int((y1 - y) * z))
    for g in range(-1000, 1400, 100): cv2.line(im, at(g, y0), at(g, y1), (238, 238, 238)); cv2.line(im, at(x0, g), at(x1, g), (205, 205, 205) if g == 0 else (238, 238, 238))
    cv2.fillPoly(im, [f(q) for q in A], (200, 228, 200), cv2.LINE_AA, 4); cv2.polylines(im, [f(q) for q in B], True, (0, 0, 255), 1, cv2.LINE_AA, 4); cv2.polylines(im, [f(q) for q in A], True, (0, 0, 0), 1, cv2.LINE_AA, 4)
    for c in P[n].contours:
        for p in c.points:
            if p.type: q = at(p.x, p.y); (cv2.circle(im, q, 3, (0, 140, 0), -1) if p.smooth else cv2.rectangle(im, (q[0] - 2, q[1] - 2), (q[0] + 2, q[1] + 2), (0, 0, 0), -1))
    cv2.putText(im, n, (4, 14), 0, .45, (0, 0, 0), 1, cv2.LINE_AA)
    for g in range(int(np.ceil(x0 / 100)) * 100, int(x1), 100): cv2.putText(im, str(g), (at(g, 0)[0] + 2, H - 4), 0, .3, (150, 150, 150), 1)
    return im


if __name__ == '__main__':
    out, z, y0, y1 = sys.argv[1], *map(float, sys.argv[2:5]); P, O = (ufoLib2.Font.open(ufo(c)) for c in ('Punch', 'OG')); rows = [np.hstack([tile(P, O, n, z, y0, y1) for n in r.split(',')]) for r in sys.argv[5:]]; W = max(r.shape[1] for r in rows)
    cv2.imwrite(out, np.vstack([cv2.copyMakeBorder(r, 0, 3, 0, W - r.shape[1], cv2.BORDER_CONSTANT, value=(255, 255, 255)) for r in rows]))
