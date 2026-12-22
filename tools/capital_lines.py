"""Cut lines set in the heading fount out of the front matter (title page, dedications, FINIS) -> scans/top/NNNN.jpg with NNNN = 1000 + 50 * page + line."""
import json, re, cv2, numpy as np, glob, os
PAGES = [5, 6, 7, 8, 9, 17, 26, 32, 33]
GREEK = {(26, 3), (26, 4), (32, 3), (32, 4), (32, 5), (32, 6), (32, 8), (32, 9), (32, 10), (32, 12), (33, 5), (33, 6), (33, 7), (33, 9), (33, 15), (33, 17)}   # not (only) in the heading fount
for f in glob.glob('scans/top/[1-9]*.jpg'):
    if int(f[-8:-4]) >= 1000: os.remove(f)
for p in PAGES:
    im = cv2.imread(f'scans/si/{p:04d}.jpg'); W = []
    for w, (x, y, a, b) in json.load(open(f'scans/ocr/si/{p:04d}.json')):
        t = re.sub('[^A-Za-z]', '', w)
        if len(t) >= 2 and sum(c.isupper() for c in t) >= .8 * len(t) and 30 < b < 90: W.append((y + b / 2, x, y, a, b, w))
    W.sort(); L = []
    for w in W:
        if L and w[0] - L[-1][-1][0] < 25: L[-1].append(w)
        else: L.append([w])
    for k, l in enumerate(L):
        if sum(len(re.sub('[^A-Za-z]', '', w[5])) for w in l) < 4 or (p, k) in GREEK: continue
        y0, y1 = min(w[2] for w in l) - 32, max(w[2] + w[4] for w in l) + 36; x0, x1 = max(min(w[1] for w in l) - 120, 0), max(w[1] + w[3] for w in l) + 200
        cv2.imwrite(f'scans/top/{1000 + 50 * p + k:04d}.jpg', im[max(y0, 0):y1, x0:x1], [1, 95]); print(p, k, [w[5] for w in sorted(l, key=lambda w: w[1])])
