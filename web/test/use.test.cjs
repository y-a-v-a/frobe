// node --test web/test/use.test.cjs   The page "In use" in Chromium (needs Playwright): the book pages, the two sheets, the menu.
const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path'), { pathToFileURL } = require('node:url'), { spawn } = require('node:child_process');
let chromium; try { ({ chromium } = require('playwright')); } catch { /* skipped below */ }
const web = path.join(__dirname, '..'), opts = { skip: !chromium }, errors = []; let browser, page;
const open = async (w, cut = 'OG') => { await page.setViewportSize({ width: w, height: 900 }); await page.goto(`${pathToFileURL(path.join(web, 'use.html'))}?cut=${cut}`); await page.evaluate(() => document.fonts.ready); };
test.before(async () => { if (!chromium) return; browser = await chromium.launch(); page = await browser.newPage(); page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text())); });
test.after(() => browser?.close());

/** The words at the start of each line on the four pages of the book. */
const lines = () => page.evaluate(() => [...document.querySelectorAll('.leaf p')].map(p => { const w = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), out = []; let y = -1e9;
  for (let n; (n = w.nextNode());) for (const m of n.data.matchAll(/[^\s\u00ad]+/g)) { const r = document.createRange(); r.setStart(n, m.index); r.setEnd(n, m.index + m[0].length); const b = r.getBoundingClientRect(); if (b.bottom > y + 12) { y = b.bottom; out.push(m[0]); } } return out; }));

for (const w of [1280, 1000, 390]) test(`${w} wide: every line keeps its words in the other cut, nothing sticks out`, opts, async () => {
  await open(w); const a = await lines(); assert.ok(a.flat().length > 60, 'lines found'); await page.click('.top [data-cut-to=Punch]'); await page.evaluate(() => document.fonts.ready); assert.deepEqual(await lines(), a);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0); await page.click('.top [data-cut-to=OG]');
});
test('the two openings are never in the same cut, and the label tells which', opts, async () => {
  for (const cut of ['OG', 'Punch']) { await open(1280, cut); const [one, two] = await page.evaluate(() => ['one', 'two'].map(id => { const e = document.getElementById(id); return [getComputedStyle(e.querySelector('p')).fontFamily, [...e.parentElement.querySelectorAll('.label b')].filter(b => b.offsetWidth).map(b => b.textContent).join()]; }));
    const other = { OG: 'Punch', Punch: 'OG' }[cut]; assert.match(one[0], new RegExp(`^"Frobe ${cut}"`)); assert.equal(one[1], cut); assert.match(two[0], new RegExp(`^"Frobe ${other}"`)); assert.equal(two[1], other); }
});
test('the switch reaches all text of the book pages, and the lines are the same in both cuts then too', opts, async () => {
  await open(1280); const before = await lines(), feat = () => page.evaluate(() => [...document.querySelectorAll('#one h2, #one h3, #one p, #two .head span, #two p, #same p')].every(e => /ss07/.test(getComputedStyle(e).fontFeatureSettings)));
  assert.equal(await feat(), false); await page.click('#own'); assert.equal(await feat(), true); assert.equal(await page.getAttribute('#own', 'aria-pressed'), 'true'); const a = await lines();
  await page.click('.top [data-cut-to=Punch]'); await page.evaluate(() => document.fonts.ready); assert.deepEqual(await lines(), a); await page.click('#own'); assert.deepEqual(await lines(), before); await page.click('.top [data-cut-to=OG]');
});
test('every character set in Frobe is in the font', opts, async () => {
  await open(1280); await page.addScriptTag({ path: path.join(web, 'data/font-og.js') }); const miss = await page.evaluate(() => { const has = new Set(Object.values(FROBE_FONTS.OG.glyphs).flatMap(g => g.u || [])), out = new Set();
    for (const e of document.querySelectorAll('h1, h2, .f, .leaf, .same p, .sheets svg')) for (const c of e.textContent) if (!/[\s\u00ad]/.test(c) && !has.has(c.codePointAt(0))) out.add(c); return [has.size, [...out]]; }); assert.ok(miss[0] > 400, 'characters known: ' + miss[0]); assert.deepEqual(miss[1], []);
});
test('the crowd was packed around the words that stand on the sheet', () => {
  const js = fs.readFileSync(path.join(web, 'js/sheets.js'), 'utf8'), big = [...fs.readFileSync(path.join(web, '../tools/site/crowd.py'), 'utf8').match(/BIG = \[(.*)\]/)[1].matchAll(/\('([^']+)', (\d+), (\d+), (\d+), (\d+)\)/g)]; assert.equal(big.length, 4);
  for (const [, s, x, y, size] of big) assert.ok(js.includes(`t('${s}', ${x}, ${y}, ${size}`), s);
});
test('each page has the same menu, and what it links to exists', () => {
  for (const f of ['index', 'use', 'making', 'evidence', 'editor']) { const h = fs.readFileSync(path.join(web, f + '.html'), 'utf8'); assert.deepEqual([...h.match(/<nav class="top"[\s\S]*?<\/nav>/)[0].matchAll(/href="([^"]+)"/g)].map(m => m[1]), ['index.html', 'index.html', 'use.html', 'making.html', 'evidence.html', 'editor.html'], f);
    for (const [, l] of h.matchAll(/(?:href|src)="((?!https?:|data:|#|mailto:)[^"$]+?)(?:#[^"]*)?"/g)) assert.ok(fs.existsSync(path.join(web, l)), `${f}: ${l}`); }
});
test('the local server hands out everything the pages link to, and nothing outside the site', async () => {
  const port = 16160 + process.pid % 700, srv = spawn('node', [path.join(web, 'serve.mjs'), String(port)]), get = async p => { const r = await fetch(`http://localhost:${port}${p}`); await r.arrayBuffer(); return [r.status, r.headers.get('content-type')]; };
  try { await new Promise(r => srv.stdout.once('data', r)); const seen = new Set();
    for (const f of ['index', 'use', 'making', 'evidence', 'editor']) for (const [, l] of fs.readFileSync(path.join(web, f + '.html'), 'utf8').matchAll(/(?:href|src)="((?!https?:|data:|#|mailto:)[^"$]+?)(?:#[^"]*)?"/g)) seen.add(new URL(l, 'http://x/web/').pathname);
    assert.ok(seen.has('/docs/sheet-og.png') && seen.has('/fonts/Frobe-OG.otf')); for (const p of seen) { const [status, type] = await get(p); assert.equal(status, 200, p); assert.notEqual(type, 'application/octet-stream', p); }
    for (const p of ['/README.md', '/.git/config', '/sources/features.fea', '/docs/%2e%2e/README.md', '/docs']) assert.equal((await get(p))[0], 404, p);
  } finally { srv.kill(); }
});
test('no errors in the console', opts, () => assert.deepEqual(errors, []));
