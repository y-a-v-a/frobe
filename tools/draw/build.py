"""sources/Frobe-OG.ufo and Frobe-Punch.ufo + sources/features.fea -> fonts/Frobe-*.{otf,ttf,woff2}.   build.py [OG|Punch ...], without a name both."""
import datetime, json, os, shutil, sys, ufoLib2
from ufo2ft import compileOTF, compileTTF
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables.ttProgram import Program
from cut import CUTS, ufo, evidence
VERSION = (2, 0)
WHAT = {'OG': 'The text roman of Johann Froben, Basel, measured and averaged from the Novum Instrumentum omne of 1516. Outlines follow the printed impression without correction.',
        'Punch': 'The text roman of Johann Froben, Basel, 1516, led back from the average print towards the punches it was cast from: rounding undone, some ink taken off, straight lines straight and corners sharp. Widths and quirks are those of the book.'}


def info(f, cut):
    b = lambda n: f[n].getBounds(f); i = f.info; ys = [g.getBounds(f) for g in f if g.contours or g.components]
    i.familyName = 'Frobe'; i.styleName = cut; i.styleMapFamilyName = f'Frobe {cut}'; i.styleMapStyleName = 'regular'
    i.openTypeNamePreferredFamilyName, i.openTypeNamePreferredSubfamilyName, i.openTypeNameWWSFamilyName, i.openTypeNameWWSSubfamilyName = 'Frobe', cut, f'Frobe {cut}', 'Regular'      # one family with two members; neither is bolder or wider than the other
    i.versionMajor, i.versionMinor = VERSION; i.unitsPerEm = 1000
    # 1000 units = the metal body = Froben's line pitch. ascender - descender = 1000 and no line gap, so "line-height: normal" is his solid setting
    i.ascender, i.descender = 700, -300; i.openTypeHheaAscender, i.openTypeHheaDescender, i.openTypeHheaLineGap = 700, -300, 0; i.openTypeOS2TypoAscender, i.openTypeOS2TypoDescender, i.openTypeOS2TypoLineGap = 700, -300, 0
    i.openTypeOS2WinAscent = round(max(y.yMax for y in ys)) + 2; i.openTypeOS2WinDescent = -round(min(y.yMin for y in ys)) + 2; i.openTypeOS2Selection = [7]
    i.xHeight = round(b('x').yMax); i.capHeight = round(b('H').yMax); i.italicAngle = 0; i.openTypeOS2WeightClass = 400; i.openTypeOS2WidthClass = 5; i.openTypeOS2VendorID = 'NONE'; i.openTypeOS2Type = []
    i.postscriptFontName = f'Frobe-{cut}'; i.postscriptFullName = f'Frobe {cut}'; i.postscriptUnderlinePosition = -120; i.postscriptUnderlineThickness = 40
    i.openTypeNameDescription = WHAT[cut]
    i.openTypeNameDesigner = 'After the types of Johann Froben, 1516'; i.openTypeOS2FamilyClass = [1, 0]
    i.copyright = open('OFL.txt').readline().strip(); i.openTypeNameLicense = 'This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is available with a FAQ at: https://openfontlicense.org'; i.openTypeNameLicenseURL = 'https://openfontlicense.org'


def order(f, ev):
    rank = lambda n: (0 if n == '.notdef' else 1 if n == 'space' else 2, min(f[n].unicodes) if f[n].unicodes else 1 << 20, n); f.glyphOrder = sorted((g.name for g in f), key=rank)


def solid(f):
    """For TrueType, which can keep a letter and its accent as references to both: where parts are turned or touch, they become one outline."""
    import copy; from fontTools.pens.recordingPen import DecomposingRecordingPen
    t = copy.deepcopy(f); apart = lambda a, b: a.xMax < b.xMin or b.xMax < a.xMin or a.yMax < b.yMin or b.yMax < a.yMin
    for g in t:
        b = [c.getBounds(f) for c in g.components]
        if b and (g.contours or any(tuple(c.transformation)[:4] != (1, 0, 0, 1) for c in g.components) or any(not apart(x, y) for i, x in enumerate(b) for y in b[:i])):
            r = DecomposingRecordingPen(f, reverseFlipped=True); f[g.name].draw(r); g.clearContours(); g.clearComponents(); r.replay(g.getPen())
    return t


def build(cut):
    f = ufoLib2.Font.open(ufo(cut)); ev = json.load(open(evidence(cut))); info(f, cut); order(f, ev); f.features.text = open('sources/features.fea').read(); to = f'fonts/Frobe-{cut}.'
    # colour every glyph by origin, so any font editor shows at a glance what is Froben's and what is not
    for g in f: g.markColor = '0.55,0.75,0.55,1' if ev.get(g.name, {}).get('status') == 'attested' else '0.9,0.65,0.35,1'
    f.save(ufo(cut), overwrite=True); os.makedirs('fonts', exist_ok=True); shutil.copyfile('OFL.txt', 'fonts/OFL.txt')   # the license travels with the fonts
    os.environ.setdefault('SOURCE_DATE_EPOCH', str(int(datetime.datetime(2026, 1, 1).timestamp())))
    otf = compileOTF(f, removeOverlaps=True, optimizeCFF=0); otf.save(to + 'otf')
    ttf = compileTTF(solid(f), removeOverlaps=True, flattenComponents=True)
    # no hinting, but let rasterizers smooth at every size and keep thin strokes from dropping out
    gasp = newTable('gasp'); gasp.gaspRange = {0xFFFF: 15}; prep = newTable('prep'); prep.program = Program(); prep.program.fromAssembly(['PUSHW[]', '511', 'SCANCTRL[]', 'PUSHB[]', '4', 'SCANTYPE[]']); ttf['gasp'], ttf['prep'] = gasp, prep
    ttf.save(to + 'ttf'); w = TTFont(to + 'otf'); w.flavor = 'woff2'; w.save(to + 'woff2')
    print(cut, len(f), 'glyphs', {e: os.path.getsize(to + e) for e in ('otf', 'ttf', 'woff2')}, 'x', f.info.xHeight, 'H', f.info.capHeight)


if __name__ == '__main__':
    for cut in sys.argv[1:] or CUTS: build(cut)
