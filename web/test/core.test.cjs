// node --test web/test   The JavaScript writers are checked against the UFO on disk and, through fontTools if present, against the built font.
const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path'), os = require('node:os'), { execFileSync } = require('node:child_process');
const root = path.join(__dirname, '../..'), Frobe = require('../js/frobe.js');
globalThis.window = globalThis; require('../data/font-og.js'); require('../data/font-punch.js'); const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frobe-'));
const py = (code, ...a) => execFileSync('python3', ['-c', code, ...a], { cwd: root, encoding: 'utf8' });
const hasPy = (() => { try { py('import fontTools'); return true; } catch { return false; } })();

for (const cut of ['OG', 'Punch']) {
  const F = FROBE_FONTS[cut], base = Frobe.fromBase64(F.otf);
test(`${cut}: glif writer reproduces the files in sources/`, () => {
  let n = 0; for (const g of F.order) { assert.equal(Frobe.glif(g, F.glyphs[g]), fs.readFileSync(path.join(root, `sources/Frobe-${cut}.ufo/glyphs`, F.glyphs[g].f), 'utf8'), g); n++; }
  assert.equal(n, F.order.length);
});
test(`${cut}: reversing twice gives the same outline`, () => {
  for (const g of F.order) for (const c of F.glyphs[g].c) { const r = Frobe.reverse(Frobe.reverse(c)), k = r.findIndex(p => p[0] === c[0][0] && p[1] === c[0][1] && p[2] === c[0][2]); assert.deepEqual([...r.slice(k), ...r.slice(0, k)], c, g); }
});
test(`${cut}: OTF written in JavaScript equals the UFO glyph by glyph`, { skip: !hasPy }, () => {
  const f = path.join(tmp, 'a.otf'); fs.writeFileSync(f, Frobe.buildOTF(F.glyphs, F.order, base));
  console.log(py(`
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.areaPen import AreaPen
import ufoLib2
a = TTFont(sys.argv[1], checkChecksums=2); u = ufoLib2.Font.open('sources/Frobe-${cut}.ufo'); o = TTFont('fonts/Frobe-${cut}.otf'); ga, go = a.getGlyphSet(), o.getGlyphSet()
assert a.getGlyphOrder() == o.getGlyphOrder() and a.getBestCmap() == o.getBestCmap() and a.reader['GSUB'] == o.reader['GSUB'], 'tables'
for n in a.getGlyphOrder():
    assert a['hmtx'][n][0] == o['hmtx'][n][0] and abs(a['hmtx'][n][1] - o['hmtx'][n][1]) <= 1, (n, a['hmtx'][n], o['hmtx'][n])
    p, q, r, s = BoundsPen(ga), BoundsPen(u), AreaPen(ga), AreaPen(u); ga[n].draw(p); u[n].draw(q); ga[n].draw(r); u[n].draw(s)
    assert (p.bounds is None) == (q.bounds is None) and (p.bounds is None or max(abs(x - y) for x, y in zip(p.bounds, q.bounds)) <= 1), (n, p.bounds, q.bounds); assert abs(r.value - s.value) < 600, (n, r.value, s.value)
for t, k in (('hhea', ('advanceWidthMax', 'minLeftSideBearing', 'minRightSideBearing', 'xMaxExtent')), ('head', ('xMin', 'yMin', 'xMax', 'yMax')), ('OS/2', ('xAvgCharWidth', 'usWinAscent', 'usWinDescent'))):
    for x in k: assert abs(getattr(a[t], x) - getattr(o[t], x)) <= (2 if x == 'xMaxExtent' else 1), (t, x, getattr(a[t], x), getattr(o[t], x))
a.save(sys.argv[1] + '.2.otf'); print(len(ga), 'glyphs equal')`, f).trim());
});
test(`${cut}: WOFF unpacks to the same tables`, { skip: !hasPy }, async () => {
  const otf = Frobe.buildOTF(F.glyphs, F.order, base); fs.writeFileSync(path.join(tmp, 'b.otf'), otf); fs.writeFileSync(path.join(tmp, 'b.woff'), await Frobe.toWOFF(otf));
  py(`import sys
from fontTools.ttLib import TTFont
a, b = TTFont(sys.argv[1], checkChecksums=2), TTFont(sys.argv[2], checkChecksums=2)
assert b.flavor == 'woff' and all(a.reader[t] == b.reader[t] for t in a.reader.keys())`, path.join(tmp, 'b.otf'), path.join(tmp, 'b.woff'));
});
test(`${cut}: UFO zip opens and compiles`, { skip: !hasPy }, () => {
  fs.writeFileSync(path.join(tmp, 'c.zip'), Frobe.ufoZip(F.glyphs, F));
  py(`import sys, zipfile, os, ufoLib2
z = zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; z.extractall(sys.argv[2]); a = ufoLib2.Font.open(sys.argv[2] + '/Frobe-${cut}.ufo', validate=True); b = ufoLib2.Font.open('sources/Frobe-${cut}.ufo')
assert a.glyphOrder == b.glyphOrder and a.info == b.info and all(a[n] == b[n] for n in a.glyphOrder)`, path.join(tmp, 'c.zip'), tmp);
});
}
test('every character of the Latin code pages has a glyph', () => {
  const F = FROBE_FONTS.OG, have = new Set(F.order.flatMap(g => F.glyphs[g].u)), miss = new Set();
  for (const page of ['windows-1252', 'windows-1250', 'windows-1254', 'windows-1257', 'iso-8859-2', 'iso-8859-3', 'iso-8859-4', 'iso-8859-10', 'iso-8859-13', 'iso-8859-14', 'iso-8859-15'])
    for (const c of new TextDecoder(page).decode(Uint8Array.from({ length: 256 }, (_, i) => i))) if (!/[\p{C}\ufffd]/u.test(c) && !have.has(c.codePointAt(0))) miss.add(c);
  for (const c of 'ȘșȚț') if (!have.has(c.codePointAt(0))) miss.add(c);                 // ISO 8859-16, which Node does not know
  for (let c = 0x100; c < 0x180; c++) if (!have.has(c)) miss.add(String.fromCodePoint(c));
  assert.deepEqual([...miss], []);
});
test('letters typed as letter + mark, small capitals and the long s know the accented letters', { skip: !(hasPy && (() => { try { py('import uharfbuzz'); return true; } catch { return false; } })()) }, () => {
  py(`
import uharfbuzz as hb, unicodedata as U
from fontTools.ttLib import TTFont
for x in ('OG.otf', 'OG.ttf', 'Punch.otf', 'Punch.ttf'):
    f = hb.Font(hb.Face(open(f'fonts/Frobe-{x}', 'rb').read())); cm = TTFont(f'fonts/Frobe-{x}').getBestCmap(); names = TTFont(f'fonts/Frobe-{x}').getGlyphOrder()
    def shape(t, **k): b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(f, b, k); return [names[g.codepoint] for g in b.glyph_infos]
    letters = [chr(c) for c in cm if U.category(chr(c)) in ('Lu', 'Ll') and 0xBF < c < 0x1F00]
    for c in letters: assert shape(U.normalize('NFD', c)) == shape(c), (x, c, shape(U.normalize('NFD', c)))
    for c in letters:
        if len(U.normalize('NFD', c)) == 2: assert all(g.endswith('.sc') for g in shape(c, smcp=True, c2sc=True)) or c in '\u0130', (x, c)
    assert shape('s\u00e9s', ss01=True) == ['longs', 'eacute', 's'] and shape('i\u0301') == ['iacute'] and shape('i\u0342')[0] == 'i'`);
});
test('J and U are I and V until ss07 is on, then every form of them has a shape of its own', { skip: !(hasPy && (() => { try { py('import uharfbuzz'); return true; } catch { return false; } })()) }, () => {
  py(`
import uharfbuzz as hb, unicodedata as U
from fontTools.ttLib import TTFont
for x in ('OG.otf', 'OG.ttf', 'Punch.otf', 'Punch.ttf'):
    f = hb.Font(hb.Face(open(f'fonts/Frobe-{x}', 'rb').read())); t = TTFont(f'fonts/Frobe-{x}'); cm = t.getBestCmap(); names = t.getGlyphOrder(); shapes = t.getGlyphSet()
    def shape(s, **k): b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); hb.shape(f, b, k); return [names[g.codepoint] for g in b.glyph_infos]
    assert shape('JU') == ['J', 'U'] and [shapes[n].width for n in 'JU'] == [shapes[n].width for n in 'IV'], x
    assert shape('Jupiter', ss07=True)[:3] == ['J.alt', 'u', 'p'] and shape('U\u0308ber', ss07=True)[0] == 'Udieresis.alt' and shape('IVj', ss07=True) == ['I', 'V', 'j'], x
    assert shape('Ju', ss07=True, smcp=True, c2sc=True) == ['j.sc.alt', 'u.sc.alt'] and shape('JU', salt=True) == ['J.alt', 'U.alt'], x
    for c in map(chr, cm):
        if U.normalize('NFD', c)[0] in 'JU\u0132':
            assert shape(c, ss07=True) == [cm[ord(c)] + '.alt'], (x, c)
            if c != '\u0132': assert shape(c, ss07=True, c2sc=True)[0].endswith('.sc.alt'), (x, c)`);
});
test('both cuts have the same glyphs, characters, widths and features', () => {
  const [a, b] = ['OG', 'Punch'].map(c => FROBE_FONTS[c]); assert.deepEqual(a.order, b.order); assert.equal(a.ufo['features.fea'], b.ufo['features.fea']);
  for (const n of a.order) { assert.equal(a.glyphs[n].w, b.glyphs[n].w, n); assert.deepEqual(a.glyphs[n].u, b.glyphs[n].u, n); assert.equal(!Frobe.bounds(Frobe.resolve(a.glyphs, n)), !Frobe.bounds(Frobe.resolve(b.glyphs, n)), n); }
});
