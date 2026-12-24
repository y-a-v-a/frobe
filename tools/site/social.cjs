/* NODE_PATH=$(npm root -g) node tools/site/social.cjs   Draws docs/social-preview-*.png, 1280 x 640. Needs Playwright, and Pillow for Python.
 * Uses only what is in web/: the ink and photograph of folio 192, the words typed over it, and the outlines of the font. */
const { chromium } = require('playwright'), fs = require('node:fs'), os = require('node:os'), path = require('node:path'), { pathToFileURL } = require('node:url');
const { execFileSync } = require('node:child_process'), SMALL = 'import sys; from PIL import Image as I; I.open(sys.argv[1]).convert("RGB").quantize(256, dither=I.Dither.FLOYDSTEINBERG).save(sys.argv[1], optimize=True)';
const root = path.join(__dirname, '../..'), out = path.join(root, 'docs'), W = 1280, H = 640;

/* runs in the page; every picture is an SVG of 1280 x 640 */
function draw() {
  const F = FROBE_FONTS.OG.glyphs, J = FROBE_JOHN, RED = '#ff2818', BLUE = '#00b4e6', INK = '#0b0b0c', esc = s => s.replace(/&/g, '&amp;');
  const d = n => Frobe.path(Frobe.resolve(F, n)), ctx = document.createElement('canvas').getContext('2d'); ctx.font = `${J.size * 10}px "Frobe OG"`; const wide = s => ctx.measureText(s).width / 10;
  const line = (x, y, size, s, fill = INK, more = '') => `<text x="${x}" y="${y}" font-size="${size}" fill="${fill}" ${more}>${s}</text>`;

  /* 1. Frobe in five letters cut from the page, the font laid over them a little off, like a second ink */
  const print = () => {
    const k = .578, z = k * 1000 / J.size, from = { F: [8, 'comp̃henderunt.Fuit', 16], r: [19, 'receperunt', 0], o: [2, 'Hoc', 1], b: [8, 'bræ', 0], e: [3, 'erat', 0] }, base = 480; let x = (1280 - 2042 * k) / 2 - 6, red = '', blue = '';
    for (const [c, [l, word, at]] of Object.entries(from)) {
      const [, wx, wy] = J.lines[l].find(w => w[0] === word), i = word.indexOf(c, at - 1), gx = wx + wide(word.slice(0, i)), b = Frobe.bounds(F[c].c), l0 = b[0] / 1000 * J.size - 1.5, r0 = b[2] / 1000 * J.size + ('Fr'.includes(c) ? -.4 : 1.5), t0 = b[3] / 1000 * J.size + 4;
      red += `<svg x="${x + l0 * z}" y="${base - t0 * z}" width="${(r0 - l0) * z}" height="${(t0 + 5) * z}" viewBox="${gx + l0} ${wy - t0} ${r0 - l0} ${t0 + 5}"><image href="img/john-ink.webp" width="${J.w}" height="${J.h}"/></svg>`;
      blue += `<path transform="translate(${x + 15} ${base + 11}) scale(${k} ${-k})" d="${d(c)}"/>`; x += F[c].w * k;
    }
    return `<rect width="1280" height="640" fill="#fff"/><g filter="url(#crisp)">${red}</g><g fill="${BLUE}" style="mix-blend-mode:multiply">${blue}</g>` + line(52, 582, 41, 'Red is the ink of 1516, blue is the font.') + line(1236, 582, 41, 'The type of Iohann Froben', INK, 'text-anchor="end"');
  };

  /* 2. The O laid over the Q it was made from */
  const tail = () => {
    const all = Frobe.bounds(F.Q.c), k = 552 / (all[3] - all[1]), big = c => Frobe.bounds(F[c].c.filter((q, i) => i && q.length > 8)), q = big('Q'), o = big('O');
    return `<rect width="1280" height="640" fill="${BLUE}"/><g transform="translate(${46 - all[0] * k} ${44 + all[3] * k}) scale(${k} ${-k})"><path d="${d('Q')}" fill="#fff"/><path transform="translate(${q[0] - o[0]} ${q[1] - o[1]})" d="${d('O')}" fill="${INK}"/></g>` +
      line(600, 196, 100, 'The O is a Q') + line(600, 298, 100, 'that lost its tail') + line(602, 408, 41, 'Frobe, the type of Iohann Froben,') + line(602, 456, 41, 'Basel 1516');
  };

  /* 3. The beginning of John, from photograph to ink to outline to type */
  const beginning = () => {
    const x0 = 26, y0 = 22, z = 1280 / 1084, h = 516, cut = [x0, 445, 661, 846, x0 + 1084].map(x => (x - x0) * z), at = `translate(${-x0 * z} ${-y0 * z}) scale(${z})`, words = J.lines.slice(0, 6).flat(), set = s => `<g transform="${at}" font-size="${J.size}" ${s}>${words.map(([t, x, y]) => `<text x="${x}" y="${y}">${esc(t)}</text>`).join('')}</g>`;
    const img = n => `<image transform="${at}" href="img/john-${n}" width="${J.w}" height="${J.h}"/>`, band = (i, bg, s) => `<g clip-path="url(#c${i})"><rect width="1280" height="${h}" fill="${bg}"/>${s}</g>`;
    return `<defs>${[0, 1, 2, 3].map(i => `<clipPath id="c${i}"><rect x="${cut[i]}" width="${cut[i + 1] - cut[i]}" height="${h}"/></clipPath>`).join('')}</defs><rect width="1280" height="640" fill="#fff"/>` +
      band(0, '#fff', img('photo.jpg')) + band(1, '#fff', img('ink.webp')) + band(2, '#fff', set(`fill="none" stroke="${BLUE}" stroke-width="2.3"`)) + band(3, INK, set('fill="#fff"')) +
      `<rect y="${h}" width="1280" height="${640 - h}" fill="${RED}"/>` + line(44, 608, 100, 'Frobe') + line(1236, 593, 41, 'A typeface from the press of Iohann Froben, 1516', INK, 'text-anchor="end"');
  };
  /* 4. One word in both cuts */
  const cuts = () => { const word = f => line(640, 372, 452, 'Regina', INK, `text-anchor="middle" style="font-family:'Frobe ${f}'"`), side = (x, i, bg, s) => `<clipPath id="h${i}"><rect x="${x}" width="640" height="640"/></clipPath><g clip-path="url(#h${i})"><rect width="1280" height="640" fill="${bg}"/>${s}</g>`;
    return side(0, 0, RED, word('OG')) + side(640, 1, BLUE, word('Punch')) + line(52, 598, 41, 'Frobe OG, the print', INK, `style="font-family:'Frobe OG'"`) + line(1228, 598, 41, 'Frobe Punch, the metal', INK, `text-anchor="end" style="font-family:'Frobe Punch'"`); };
  return { print: print(), tail: tail(), beginning: beginning(), cuts: cuts() };
}

(async () => {
  fs.mkdirSync(out, { recursive: true }); const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frobe-')), file = path.join(tmp, 'social.html');
  fs.writeFileSync(file, `<!DOCTYPE html><meta charset="utf-8"><base href="${pathToFileURL(path.join(root, 'web'))}/"><link rel="stylesheet" href="style.css"><style>body{background:#fff}svg.all{display:block;font-family:"Frobe OG"}</style><p style="font-family:'Frobe OG'">a</p><p style="font-family:'Frobe Punch'">a</p><div id="here"></div><script src="data/font-og.js"></script><script src="data/john.js"></script><script src="js/frobe.js"></script>`);
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: W, height: H }, colorScheme: 'light' }); p.on('pageerror', e => { throw e; }); p.on('requestfailed', r => { throw new Error(`missing: ${r.url()}`); });
  try {
    await p.goto(pathToFileURL(file).href); await p.evaluate(() => document.fonts.ready);
    for (const [name, svg] of Object.entries(await p.evaluate(draw))) {
      await p.evaluate(s => { document.body.innerHTML = `<svg class="all" width="1280" height="640" viewBox="0 0 1280 640"><defs><filter id="crisp" x="0" y="0" width="100%" height="100%"><feGaussianBlur stdDeviation="2.4"/><feComponentTransfer><feFuncA type="linear" slope="5" intercept="-1.9"/></feComponentTransfer></filter></defs>${s}</svg>`; }, svg);
      await p.evaluate(() => Promise.all([...document.querySelectorAll('image')].map(i => { const m = new Image(); m.src = i.href.baseVal; return m.decode(); }))); await p.waitForTimeout(200);
      const f = path.join(out, `social-preview-${name}.png`); await p.screenshot({ path: f, clip: { x: 0, y: 0, width: W, height: H } });
      if (fs.statSync(f).size > 3e5) execFileSync('python3', ['-c', SMALL, f]);      // some messengers skip larger previews
      console.log(path.relative(root, f), Math.round(fs.statSync(f).size / 1024), 'KB');
    }
  } finally { await b.close(); fs.rmSync(tmp, { recursive: true }); }
})();
