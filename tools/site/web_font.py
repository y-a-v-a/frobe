"""web/data/font-og.js and font-punch.js: outlines, metrics and source texts from the UFOs, plus the built OTFs as base64. Needs only ufoLib2.
python3 tools/site/web_font.py [OG|Punch ...]"""
import base64, json, os, plistlib, sys, ufoLib2
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../draw'))
from cut import CUTS, ufo
import hand
WEB = 'web'
KIND = {'curve': 1, 'line': 3}                                              # 0 handle, 1/2 smooth/corner curve point, 3/4 smooth/corner line point


def dump(name, obj): os.makedirs(f'{WEB}/data', exist_ok=True); open(f'{WEB}/data/{name}.js', 'w').write(f'window.FROBE_{name.upper()} = {json.dumps(obj, separators=(",", ":"), ensure_ascii=False)};\n')


def font(cut):
    u = ufo(cut); f = ufoLib2.Font.open(u); i = f.info; G = {}; files = plistlib.load(open(f'{u}/glyphs/contents.plist', 'rb')); n = lambda v: round(v, 3) if v % 1 else int(v)
    for g in f:
        G[g.name] = dict(w=n(g.width), u=list(g.unicodes), c=[[[n(p.x), n(p.y), 0 if p.type is None else KIND[p.type] + (0 if p.smooth else 1)] for p in c.points] for c in g.contours], k=[[c.baseGlyph, *map(n, c.transformation)] for c in g.components], f=files[g.name], m=g.lib.get('public.markColor', ''))
    texts = {p: open(f'{u}/{p}').read() for p in ('metainfo.plist', 'fontinfo.plist', 'lib.plist', 'layercontents.plist', 'features.fea', 'glyphs/contents.plist')}
    o = dict(cut=cut, family=i.familyName, style=i.styleName, version=f'{i.versionMajor}.{i.versionMinor:03d}', upm=1000, asc=i.ascender, desc=i.descender, x=i.xHeight, H=i.capHeight, order=f.glyphOrder, hand=hand.changed(cut, f), glyphs=G, ufo=texts, otf=base64.b64encode(open(f'fonts/Frobe-{cut}.otf', 'rb').read()).decode())
    open(f'{WEB}/data/font-{cut.lower()}.js', 'w').write(f'(window.FROBE_FONTS ??= {{}}).{cut} = {json.dumps(o, separators=(",", ":"), ensure_ascii=False)};\n'); return f


if __name__ == '__main__':
    for cut in sys.argv[1:] or CUTS: print(len(font(cut)), f'glyphs -> web/data/font-{cut.lower()}.js')
