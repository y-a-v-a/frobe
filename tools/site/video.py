"""Pictures for tools/site/video.cjs: the same g from 360 places in the book, melting into its median. Needs the scans and work/reg.pkl. Writes work/video/g-*.jpg."""
import json, os, pickle, numpy as np, cv2
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
SORT, W, H, UNIT, MID = 'g', 1080, 900, 1010 / 900, (221, 62)                # picture in pixels, units per pixel, the units in its middle
PAPER = np.array([214, 230, 241], np.float32)                               # one paper for all, so that nothing flickers


def crop(a):
    p, v = a; from_ = json.load(open(f'work/seg/si_{p:04d}.json')); im = cv2.imread(f'scans/si/{p:04d}.jpg'); h, w = im.shape[:2]; im = cv2.warpAffine(im, cv2.getRotationMatrix2D((w / 2, h / 2), from_['angle'], 1), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); out = []
    for n, x, y, k in v:
        s = UNIT * k; q = cv2.warpAffine(im, np.float32([[s, 0, x + MID[0] * k - W / 2 * s], [0, s, y - MID[1] * k - H / 2 * s]]), (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        out.append((n, np.clip(q / np.percentile(q, 72, axis=(0, 1)), 0, 1.12)))
    return out


if __name__ == '__main__':
    os.makedirs('work/video', exist_ok=True); M = json.load(open('research/metrics.json'))['sorts'][SORT]; I = sorted((i for i in pickle.load(open('work/reg.pkl', 'rb')) if i['sort'] == SORT and i.get('q', 0) > .955), key=lambda i: -i['q'])[:360]
    by = defaultdict(list); o = np.random.default_rng(1516).permutation(len(I)); [by[I[j]['page']].append((n, I[j]['x'] + I[j]['dx'] * I[j]['s'] / 84 - M['left'] * I[j]['s'] / 1000, I[j]['base'] + I[j]['dy'] * I[j]['s'] / 84, I[j]['s'] / 1000)) for n, j in enumerate(o)]
    steps = np.unique(np.round(np.geomspace(1, 360, 60)).astype(int)); total = np.zeros((H, W, 3), np.float32); got = {}
    with ProcessPoolExecutor(4) as ex: [got.update(r) for r in ex.map(crop, sorted(by.items()))]
    for n in range(360):
        total += got[n]
        if n + 1 in steps:                                                  # the newest print over the mean of all so far; it fades as they add up
            w = 1 if n == 0 else .8 * (1 - n / 359) ** .5 * (1 - np.log(n + 1) / np.log(360) * .55); q = w * got[n] + (1 - w) * total / (n + 1); cv2.imwrite(f'work/video/g-{n + 1:03d}.jpg', np.clip(q * PAPER, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    json.dump(steps.tolist(), open('work/video/steps.json', 'w')); print(len(I), 'prints,', len(steps), 'pictures')
