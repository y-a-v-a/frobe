"""Hand-picked occurrences of rare sorts -> extra templates. Locations are OCR word boxes or readings of the signature lines."""
import json, sys, glob, numpy as np, cv2
from blobs import load, PITCH, patch
from classify import sheet

SIG = {'K': [(141, 253, 95), (143, 215, 93), (145, 246, 99), (147, 211, 99)], 'k': [(469, 268, 66), (471, 292, 67)],
       'X': [(273, 284, 62), (275, 243, 79), (277, 238, 60)], 'Y': [(285, 257, 68), (287, 272, 78), (289, 208, 53), (291, 246, 46)],
       'Z': [(297, 267, 72), (299, 232, 82), (301, 255, 55), (303, 256, 57)]}
FL = [8, 9, 18, 18, 21, 22, 36, 46, 46, 46, 79, 88, 94, 145, 148, 166, 166, 169, 175, 193, 238, 244, 244, 304, 334, 421, 427, 445, 514, 517, 517, 517, 526, 526, 553, 559, 565, 574]


def one(ink, lab, m, b):
    i, x, y, w, h, a, j, base = b; s = m['scale']; x0, y0, x1, y1 = max(x - 2, 0), max(y - 2, 0), x + w + 2, y + h + 2
    loc = cv2.dilate((lab[y0:y1, x0:x1] == i).astype(np.float32), np.ones((3, 3)))
    return cv2.resize(patch(ink[y0:y1, x0:x1] * loc, x - x0, base - y0, s), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).ravel()


def rot(m, ink, px, py):
    h, w = ink.shape; M = cv2.getRotationMatrix2D((w / 2, h / 2), m['angle'], 1); return M @ np.array([px, py, 1.])


if __name__ == '__main__':
    out = []; C = {}
    def page(p):
        if p not in C:
            if len(C) > 6: C.pop(next(iter(C)))
            C[p] = load('si', p)
        return C[p]
    for c, L in SIG.items():
        for p, cx, cy in L:
            m, ink, lab = page(p); h, w = ink.shape; f = .55 * w / 500; X, Y = rot(m, ink, .4 * w + cx * f, .79 * h + cy * f)
            B = [b for b in m['blobs'] if b[4] > 35 and b[3] < 90]; b = min(B, key=lambda b: np.hypot(b[1] + b[3] / 2 - X, b[2] + b[4] / 2 - Y)); d = np.hypot(b[1] + b[3] / 2 - X, b[2] + b[4] / 2 - Y)
            print(c, p, 'dist', round(d, 1), 'size', b[3], b[4]); out.append((c, p, one(ink, lab, m, b)))
    ocr = {}
    def words(p):
        if p not in ocr: ocr[p] = json.load(open(f'/tmp/claude-0/s/966951143184/scratchpad/ocr/si/{p:04d}.json'))
        return ocr[p]
    for c, pages, test in [('f_l', sorted(set(FL)), lambda w: w.lstrip('(,.').startswith('fl') and w[2:3] in 'aeou'), ('parenleft', [p for p in range(8, 32)], lambda w: '(' in w), ('parenright', [p for p in range(8, 32)], lambda w: ')' in w)]:
        for p in pages:
            for w, bx in words(p):
                if not test(w): continue
                m, ink, lab = page(p); X, Y = rot(m, ink, bx[0], bx[1] + bx[3] / 2); s = m['scale'] / PITCH
                B = [b for b in m['blobs'] if abs(b[2] + b[4] / 2 - Y) < 28 and X - 12 < b[1] < X + bx[2] + 12]
                if c == 'f_l': B = [b for b in B if abs(b[1] - X) < 14 and b[4] > 55 * s and 26 * s < b[3] < 45 * s]
                else: B = [b for b in B if b[4] > 58 * s and 8 * s < b[3] < 24 * s and b[7] - b[2] < 70 * s and b[2] + b[4] - b[7] > 5 * s]
                for b in B: out.append((c, p, one(ink, lab, m, b)))
    sheet([o[2] for o in out], [f'{k} {o[0]} {o[1]}' for k, o in enumerate(out)], 'work/seeds.png'); np.savez('work/seeds.npz', c=[o[0] for o in out], F=np.array([o[2] for o in out]))
    print(len(out))
