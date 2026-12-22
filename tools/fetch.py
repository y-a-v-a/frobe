"""Download the scans from the Internet Archive into scans/ (about 1.5 GB). Files that are already there are skipped.

scans/si/NNNN.jpg      234 full pages (the front matter, every third page after that, and pages with rare sorts)
scans/top/NNNN.jpg     the running heads of every page
scans/ocr/si/NNNN.json words and boxes of the archive's own OCR, used only to find places, never for shapes

usage: fetch.py [folder]
"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
ITEM = 'nouuminstrument00eras'; HOST = 'https://iiif.archive.org'; OUT = sys.argv[1] if len(sys.argv) > 1 else 'scans'
PAGE = f'{HOST}/image/iiif/3/{ITEM}%2F{ITEM}_jp2.zip%2F{ITEM}_jp2%2F{ITEM}_%04d.jp2/%s/max/0/default.jpg'
EXTRA = [141, 143, 147, 224, 225, 273, 275, 279, 285, 287, 291, 297, 299, 303, 465, 467, 471, 473]          # 224 is the page kept for the test
FULL = sorted({*range(5, 37), *range(37, 588, 3), *EXTRA})


def get(job):
    path, url, words = job
    if os.path.exists(path): return
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=240) as r: d = r.read()
            if words: d = json.dumps([(i['body']['value'], [int(float(v)) for v in i['target'].split('xywh=')[1].split(',')]) for i in json.loads(d).get('items', [])]).encode()
            os.makedirs(os.path.dirname(path), exist_ok=True); open(path + '.part', 'wb').write(d); os.replace(path + '.part', path); return
        except Exception as e: err = e
    print('failed', path, err, flush=True)


def jobs():
    for n in FULL: yield f'{OUT}/si/{n:04d}.jpg', PAGE.replace('%04d', f'{n:04d}').replace('%s', 'full'), False
    for n in range(34, 588): yield f'{OUT}/top/{n:04d}.jpg', PAGE.replace('%04d', f'{n:04d}').replace('%s', 'pct:0,5,100,10'), False
    for n in range(5, 591): yield f'{OUT}/ocr/si/{n:04d}.json', f'{HOST}/iiif/3/annotations/{ITEM}/{ITEM}_djvu.xml/{n}.json', True


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(get, jobs()))                 # four at a time: be kind to the archive
