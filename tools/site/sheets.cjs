/* NODE_PATH=$(npm root -g) node tools/site/sheets.cjs   Takes the pictures of the two sheets on web/use.html: docs/sheet-og.png and docs/sheet-punch.png, 2000 x 2828.
 * Run it after a change to a font or to web/js/sheets.js. Needs Playwright, and Pillow for Python. */
const { chromium } = require('playwright'), path = require('node:path'), { pathToFileURL } = require('node:url'), { execFileSync } = require('node:child_process');
const SMALL = 'import sys; from PIL import Image as I; I.open(sys.argv[1]).convert("RGB").quantize(64, dither=I.Dither.NONE).save(sys.argv[1], optimize=True)', root = path.join(__dirname, '../..');
(async () => {
  const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1000, height: 1414 }, deviceScaleFactor: 2 }); await p.goto(pathToFileURL(path.join(root, 'web/use.html')).href); await p.evaluate(() => document.fonts.ready);
  for (const id of ['sheet-og', 'sheet-punch']) {
    await p.evaluate(id => { const s = document.querySelector(`#${id} svg`); s.style.cssText = 'position:fixed;inset:0;width:1000px;height:1414px;z-index:9;outline:0'; document.body.append(s); }, id); await p.waitForTimeout(200);
    const f = path.join(root, 'docs', id + '.png'); await p.screenshot({ path: f }); execFileSync('python3', ['-c', SMALL, f]); console.log(f); }
  await b.close();
})();
