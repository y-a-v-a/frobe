"""Download the scans from the Internet Archive into scans/ (about 1.1 GB). Files that are already there are skipped.

scans/si/NNNN.jpg      every page with text
scans/rome/NNNN.jpg    20 pages of the second copy, with the signatures K, X, Y, Z and k
scans/top/NNNN.jpg     the running heads of every page
scans/ocr/si/NNNN.json words and boxes of the archive's own OCR, used only to find places, never for shapes

usage: fetch.py [folder]
"""
import json, os, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
ITEM = 'nouuminstrument00eras'; HOST = 'https://iiif.archive.org'; OUT = sys.argv[1] if len(sys.argv) > 1 else 'scans'
PAGE = f'{HOST}/image/iiif/3/{ITEM}%2F{ITEM}_jp2.zip%2F{ITEM}_jp2%2F{ITEM}_%04d.jp2/%s/max/0/default.jpg'
ROME = 'bub_gb_wd8jyWdVYRYC'                                                # the copy in the Biblioteca Nazionale Centrale, only for the rarest letters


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
    from rome import PAGES
    for n in range(5, 587): yield f'{OUT}/si/{n:04d}.jpg', PAGE.replace('%04d', f'{n:04d}').replace('%s', 'full'), False
    for n in PAGES: yield f'{OUT}/rome/{n:04d}.jpg', PAGE.replace(ITEM, ROME).replace('%04d', f'{n:04d}').replace('%s', 'full'), False
    for n in range(34, 588): yield f'{OUT}/top/{n:04d}.jpg', PAGE.replace('%04d', f'{n:04d}').replace('%s', 'pct:0,5,100,10'), False
    for n in range(5, 591): yield f'{OUT}/ocr/si/{n:04d}.json', f'{HOST}/iiif/3/annotations/{ITEM}/{ITEM}_djvu.xml/{n}.json', True


if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex: list(ex.map(get, jobs()))                 # four at a time: be kind to the archive
