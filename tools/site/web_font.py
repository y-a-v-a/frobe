"""web/data/font.js: outlines, metrics and source texts from the UFO, plus the built OTF as base64. Needs only ufoLib2."""
import base64, json, os, plistlib, ufoLib2
UFO, WEB = 'sources/Frobe-Regular.ufo', 'web'
KIND = {'curve': 1, 'line': 3}                                              # 0 handle, 1/2 smooth/corner curve point, 3/4 smooth/corner line point


def dump(name, obj): os.makedirs(f'{WEB}/data', exist_ok=True); open(f'{WEB}/data/{name}.js', 'w').write(f'window.FROBE_{name.upper()} = {json.dumps(obj, separators=(",", ":"), ensure_ascii=False)};\n')


def font():
    f = ufoLib2.Font.open(UFO); i = f.info; G = {}; files = plistlib.load(open(f'{UFO}/glyphs/contents.plist', 'rb')); n = lambda v: round(v, 3) if v % 1 else int(v)
    for g in f:
        G[g.name] = dict(w=n(g.width), u=list(g.unicodes), c=[[[n(p.x), n(p.y), 0 if p.type is None else KIND[p.type] + (0 if p.smooth else 1)] for p in c.points] for c in g.contours], k=[[c.baseGlyph, *map(n, c.transformation)] for c in g.components], f=files[g.name], m=g.lib.get('public.markColor', ''))
    texts = {p: open(f'{UFO}/{p}').read() for p in ('metainfo.plist', 'fontinfo.plist', 'lib.plist', 'layercontents.plist', 'features.fea', 'glyphs/contents.plist')}
    dump('font', dict(family=i.familyName, style=i.styleName, version=f'{i.versionMajor}.{i.versionMinor:03d}', upm=1000, asc=i.ascender, desc=i.descender, x=i.xHeight, H=i.capHeight, order=f.glyphOrder, glyphs=G, ufo=texts, otf=base64.b64encode(open('fonts/Frobe-Regular.otf', 'rb').read()).decode())); return f


if __name__ == '__main__': print(len(font()), 'glyphs -> web/data/font.js')
