"""Keeps changes made by hand when the letters are drawn again.

draw.py, supplement.py and compose.py write a draft in work/draft. research/drawn_og.json and drawn_punch.json remember what they drew the last time, one
fingerprint per glyph. A glyph in sources/ that no longer has its fingerprint was changed by hand, in the web editor or in any other. It stays as it is,
and so does everything else that is not a drawn glyph: added glyphs, removed ones, kerning, groups.

hand.py                      lists what was changed by hand
hand.py place                moves the draft into sources/, except for the letters changed by hand (redraw.sh does this)
hand.py drop OG|Punch R ...  gives up the changes to these letters: the next redraw draws them again
"""
import hashlib, json, os, sys, ufoLib2
from cut import CUTS, ufo, draft, drawn


def fingerprint(g):
    """Of what is visible: width, code points, outline, parts, anchors. Where a contour starts, the order of contours and the color of the cell do not count."""
    r = lambda *v: tuple(round(float(x), 3) + 0. for x in v); shapes = []
    for c in g.contours:
        p = [(*r(q.x, q.y), q.type or '') for q in c.points]; shapes.append(min(p[i:] + p[:i] for i in range(len(p))) if p and p[0][2] != 'move' else p)
    what = r(g.width), sorted(g.unicodes), sorted(shapes), sorted((c.baseGlyph, r(*c.transformation)) for c in g.components), sorted((a.name or '', r(a.x, a.y)) for a in g.anchors)
    return hashlib.sha256(repr(what).encode()).hexdigest()[:12]


def record(cut): return json.load(open(drawn(cut))) if os.path.exists(drawn(cut)) else None


def write(cut, old): json.dump(dict(sorted(old.items())), open(drawn(cut), 'w'), indent=0); open(drawn(cut), 'a').write('\n')


def compare(f, old):
    """(changed by hand, added, removed), as sorted names."""
    return sorted(g.name for g in f if g.name in old and fingerprint(g) != old[g.name]), sorted(g.name for g in f if g.name not in old), sorted(n for n in old if n not in f)


def changed(cut, f=None):
    """Names of the drawn letters that were changed by hand."""
    old = record(cut); return compare(f or ufoLib2.Font.open(ufo(cut)), old)[0] if old else []


def merge(f, new, old):
    """Puts the drawn glyphs of `new` into f, unless they were changed or removed by hand since `old`. Returns the new record, the names that were kept, and those of them that are drawn differently now."""
    mine, _, gone = compare(f, old); now = {g.name: fingerprint(g) for g in new}; keep = {*mine, *gone}; layer = f.layers.defaultLayer
    for g in new:
        if g.name not in keep and (g.name not in f or fingerprint(f[g.name]) != now[g.name]): layer.insertGlyph(g, overwrite=True)
    for n in old:
        if n not in now and n not in keep: del f[n]                          # the scripts do not make it anymore
    return now, mine, [n for n in mine if n in now and now[n] != old[n]]


def place(cut):
    new = ufoLib2.Font.open(draft(cut), lazy=False); old = record(cut); there = os.path.exists(ufo(cut))
    if there and old is None: sys.exit(f'{drawn(cut)} is missing, so changes by hand cannot be told apart. Nothing was written. Get it back from git.')
    f = ufoLib2.Font.open(ufo(cut), lazy=False) if there else ufoLib2.Font(); now, mine, other = merge(f, new, old or {}); f.save(ufo(cut), overwrite=True); write(cut, now)
    print(cut, len(now), 'glyphs drawn,', f'{len(mine)} kept as changed by hand: {" ".join(mine)}' if mine else 'none changed by hand')
    if other: print('  drawn differently than last time, but yours were kept:', ' '.join(other))


def main(what='list', *a):
    if what == 'place': [place(c) for c in CUTS]
    elif what == 'drop' and len(a) > 1 and a[0] in CUTS:
        old = record(a[0]); f = ufoLib2.Font.open(ufo(a[0])); mine = compare(f, old)[0]; no = [n for n in a[1:] if n not in mine]
        if no: sys.exit(f'Not changed by hand in {a[0]}: {" ".join(no)}')
        write(a[0], {**old, **{n: fingerprint(f[n]) for n in a[1:]}}); print('The next redraw draws again:', ' '.join(a[1:]))
    elif what == 'list':
        for c in CUTS:
            if record(c) is None: print(f'{c}: {drawn(c)} is missing, so changes by hand cannot be told apart'); continue
            for t, v in zip(('changed', 'added', 'removed'), compare(ufoLib2.Font.open(ufo(c)), record(c))):
                if v or t == 'changed': print(f'{c}, {t} by hand:', ' '.join(v) or 'nothing')
    else: sys.exit(__doc__)


if __name__ == '__main__': main(*sys.argv[1:])
