// node --test web/test/editor.test.cjs   Drives the editor in Chromium (needs Playwright). Works on a temporary copy of the repository.
const test = require('node:test'), assert = require('node:assert'), fs = require('node:fs'), path = require('node:path'), os = require('node:os'), { spawn, execFileSync } = require('node:child_process');
let chromium; try { ({ chromium } = require('playwright')); } catch { /* skipped below */ }
const root = path.join(__dirname, '../..'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'frobe-ed-')), port = 15160 + process.pid % 700, url = `http://localhost:${port}/web/editor.html`;
let srv, browser, page; const errors = [];
const at = async sel => { const b = await page.locator(sel).first().boundingBox(); return [b.x + b.width / 2, b.y + b.height / 2]; };
const g = n => page.evaluate(n => JSON.parse(JSON.stringify(FrobeEditor.glyphs[n])), n), on = c => c.filter(p => p[2]).length;
const key = k => page.keyboard.press(k), opts = { skip: !chromium };

test.before(async () => {
  if (!chromium) return; for (const d of ['web', 'fonts', 'sources', 'tools', 'research']) fs.cpSync(path.join(root, d), path.join(tmp, d), { recursive: true }); fs.copyFileSync(path.join(root, 'OFL.txt'), path.join(tmp, 'OFL.txt'));
  srv = spawn('node', ['web/serve.mjs', String(port)], { cwd: tmp }); await new Promise(r => srv.stdout.once('data', r));
  browser = await chromium.launch(); page = await browser.newPage({ viewport: { width: 1440, height: 900 }, acceptDownloads: true }); page.on('pageerror', e => errors.push(e.message)); page.on('console', m => m.type() === 'error' && errors.push(m.text())); await page.goto(url + '#n'); await page.waitForTimeout(500);
});
test.after(async () => { await browser?.close(); srv?.kill(); fs.rmSync(tmp, { recursive: true, force: true }); });

test('drag a point, handles follow, undo and redo', opts, async () => {
  const a = await g('n'), [x, y] = await at('[data-p="0:0"]'), k = await page.evaluate(() => FrobeEditor.view.k); await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + 20, y - 10, { steps: 4 }); await page.mouse.up();
  const b = await g('n'), d = [Math.round(20 / k), Math.round(10 / k)]; assert.deepEqual(b.c[0][0].slice(0, 2), [a.c[0][0][0] + d[0], a.c[0][0][1] + d[1]]); assert.equal(b.c[0][1][0], a.c[0][1][0] + d[0], 'handle moved along');
  await key('Control+z'); assert.deepEqual(await g('n'), a); await key('Control+Shift+z'); assert.deepEqual(await g('n'), b); await key('Control+z');
});
test('a smooth point keeps its handles in line, Alt frees them', opts, async () => {
  await page.locator('[data-p="0:0"]').click(); const n = (await g('n')).c[0].length, [x, y] = await at('[data-p="0:1"]'); await page.mouse.move(x, y); await page.mouse.down(); await page.mouse.move(x + 14, y + 25, { steps: 5 }); await page.mouse.up();
  const c = (await g('n')).c[0], p = c[0], h = c[1], o = c[n - 1], cross = (h[0] - p[0]) * (o[1] - p[1]) - (h[1] - p[1]) * (o[0] - p[0]), len = Math.hypot(h[0] - p[0], h[1] - p[1]) * Math.hypot(o[0] - p[0], o[1] - p[1]); assert.ok(Math.abs(cross / len) < .12, 'collinear ' + cross / len); await key('Control+z');
});
test('nudges merge into one undo step', opts, async () => { const a = await g('n'); await page.locator('[data-p="0:0"]').click(); await key('ArrowRight'); await key('ArrowRight'); await key('Shift+ArrowUp'); const b = await g('n'); assert.deepEqual(b.c[0][0].slice(0, 2), [a.c[0][0][0] + 2, a.c[0][0][1] + 10]); await key('Control+z'); assert.deepEqual(await g('n'), a); });
test('adding a point does not change the shape, deleting it heals the curve', opts, async () => {
  const shape = () => page.evaluate(() => Frobe.bounds(FrobeEditor.glyphs.n.c)), a = await g('n'), b0 = await shape(); const pt = await page.evaluate(() => { const s = Frobe.segments(FrobeEditor.glyphs.n.c[0]).map((s, i) => [i, Math.hypot(s.p[0][0] - s.p.at(-1)[0], s.p[0][1] - s.p.at(-1)[1]), s.p]).sort((a, b) => b[1] - a[1])[0], m = Frobe.at(s[2], .45), v = FrobeEditor.view, r = document.querySelector('#canvas').getBoundingClientRect(); return [r.left + v.x + m[0] * v.k, r.top + v.y - m[1] * v.k]; });
  await page.mouse.dblclick(...pt); const b = await g('n'); assert.equal(on(b.c[0]), on(a.c[0]) + 1); (await shape()).forEach((v, i) => assert.ok(Math.abs(v - b0[i]) <= 1.5)); await key('Delete'); const c = await g('n'); assert.equal(on(c.c[0]), on(a.c[0])); (await shape()).forEach((v, i) => assert.ok(Math.abs(v - b0[i]) <= 3, `healed ${v} ${b0[i]}`)); await key('Control+z'); await key('Control+z'); assert.deepEqual(await g('n'), a);
});
test('smooth, corner, straighten', opts, async () => {
  const a = await g('n'); await page.locator('[data-p="0:0"]').click(); await page.click('#smooth'); assert.equal((await g('n')).c[0][0][2], a.c[0][0][2] === 1 ? 2 : a.c[0][0][2] === 2 ? 1 : a.c[0][0][2]); await page.click('#undo'); const j = a.c[0].findIndex((p, i) => i && p[2]); await page.locator('[data-p="0:0"]').click(); await page.keyboard.down('Shift'); await page.locator(`[data-p="0:${j}"]`).click(); await page.keyboard.up('Shift'); await page.click('#straight'); const b = await g('n'); assert.equal(b.c[0].length, a.c[0].length - 2); assert.equal(b.c[0][1][2] > 2, true); await page.click('#undo'); assert.deepEqual(await g('n'), a);
});
test('spacing fields and side lines', opts, async () => {
  const a = await g('n'), lsb = +await page.inputValue('#lsb'), rsb = +await page.inputValue('#rsb'); await page.fill('#lsb', String(lsb + 10)); await key('Enter'); let b = await g('n'); assert.equal(b.w, a.w + 10); assert.equal(b.c[0][0][0], a.c[0][0][0] + 10); assert.equal(+await page.inputValue('#rsb'), rsb); await page.fill('#wid', '600'); await key('Enter'); assert.equal((await g('n')).w, 600);
  const v = await page.evaluate(() => { const r = document.querySelector('#canvas').getBoundingClientRect(), v = FrobeEditor.view; return [r.left + v.x + 600 * v.k, r.top + 30, v.k]; }); await page.mouse.move(v[0], v[1]); await page.mouse.down(); await page.mouse.move(v[0] - 30, v[1], { steps: 3 }); await page.mouse.up(); assert.equal((await g('n')).w, 600 - Math.round(30 / v[2])); await page.click('#revert'); assert.deepEqual(await g('n'), a);
});
test('parts: J follows I until detached; copy and paste between letters', opts, async () => {
  await page.evaluate(() => { location.hash = 'J'; }); await page.waitForTimeout(100); assert.equal(await page.locator('#detach').isVisible(), true); await page.click('#detach'); let j = await g('J'); assert.equal(j.k.length, 0); assert.ok(j.c.length > 0); await page.click('#undo'); assert.equal((await g('J')).k.length, 1);
  await page.evaluate(() => { location.hash = 'period'; }); await page.waitForTimeout(100); await page.click('#all'); await page.click('#copy'); await page.evaluate(() => { location.hash = 'n'; }); await page.waitForTimeout(100); await page.click('#paste'); assert.equal((await g('n')).c.length, 2); await page.click('#undo');
});
test('the live preview uses the edited font; edits survive a reload', opts, async () => {
  const w = () => page.evaluate(() => { const c = document.createElement('canvas').getContext('2d'); c.font = `100px ${getComputedStyle(document.querySelector('#try')).fontFamily}`; return c.measureText('n').width; }); await page.evaluate(() => { location.hash = 'n'; }); await page.fill('#wid', '900'); await key('Enter'); await page.waitForTimeout(700); assert.ok(Math.abs(await w() - 90) < .2, 'width ' + await w());
  await page.reload(); await page.waitForTimeout(900); assert.equal((await g('n')).w, 900); assert.ok(Math.abs(await w() - 90) < .2);
});
test('exports: OTF opens in fontTools, UFO opens in ufoLib2, JSON goes round', opts, async () => {
  const get = async x => { await page.click('#menu summary'); const [d] = await Promise.all([page.waitForEvent('download'), page.click(`[data-x=${x}]`)]), f = path.join(tmp, d.suggestedFilename()); await d.saveAs(f); return f; };
  const otf = await get('otf'), woff = await get('woff'), ufo = await get('ufo'), js = await get('json'); assert.deepEqual(Object.keys(JSON.parse(fs.readFileSync(js, 'utf8')).glyphs), ['n']);
  try { execFileSync('python3', ['-c', `import sys,zipfile,ufoLib2\nfrom fontTools.ttLib import TTFont\nfor p in sys.argv[1:3]: assert TTFont(p, checkChecksums=2)['hmtx']['n'][0] == 900\nzipfile.ZipFile(sys.argv[3]).extractall(sys.argv[4]); assert ufoLib2.Font.open(sys.argv[4] + '/Frobe-OG.ufo')['n'].width == 900`, otf, woff, ufo, path.join(tmp, 'x')]); } catch (e) { if (!/No module/.test(String(e.stderr))) throw e; }
  await page.click('#menu summary'); await page.click('[data-x=reset]'); await page.click('[data-x=reset]'); assert.equal((await g('n')).w === 900, false); await page.setInputFiles('#file', js); await page.waitForTimeout(200); assert.equal((await g('n')).w, 900);
});
test('save to sources writes the glif and rebuilds the font; foreign requests are refused', opts, async () => {
  await page.click('#tosrc'); await page.waitForFunction(() => /Saved|Not saved/.test(document.querySelector('#msg').textContent), null, { timeout: 60000 }); const msg = await page.textContent('#msg'); assert.match(msg, /^Saved/); assert.match(fs.readFileSync(path.join(tmp, 'sources/Frobe-OG.ufo/glyphs/n.glif'), 'utf8'), /advance width="900"/); assert.deepEqual(await page.evaluate(() => FrobeEditor.edited()), []);
  if (/not rebuilt/.test(msg)) assert.match(msg, /No module/); else { await page.reload(); await page.waitForTimeout(500); assert.equal((await g('n')).w, 900); }
  const post = (h, body) => fetch(`http://localhost:${port}/api/save`, { method: 'POST', headers: { 'content-type': 'application/json', ...h }, body: JSON.stringify(body) }).then(r => r.status);
  assert.equal(await post({}, { glyphs: {} }), 403); assert.equal(await post({ origin: 'https://example.com' }, { glyphs: { n: 'x' } }), 403); for (const o of [{ cut: 'OG', glyphs: { '../../x': 'x' } }, { cut: '../OG', glyphs: { n: 'x' } }]) assert.equal(await post({ origin: `http://localhost:${port}` }, o), 400); assert.equal((await fetch(`http://localhost:${port}/web/..%2f.git/config`)).status, 404);
});
test('each cut has its own edits; the other one can be shown and taken over', opts, async () => {
  await page.evaluate(() => { location.hash = 'n'; }); const og = await g('n'); await page.click('.top [data-cut-to=Punch]'); const pu = await g('n'); assert.notDeepEqual(pu.c, og.c); assert.equal(await page.evaluate(() => FrobeEditor.cut), 'Punch');
  await page.locator('[data-p="0:0"]').click(); await key('ArrowUp'); await page.reload(); await page.waitForTimeout(600); assert.equal(await page.evaluate(() => FrobeEditor.cut), 'Punch'); const b = await g('n'); assert.equal(b.c[0][0][1], pu.c[0][0][1] + 1); assert.deepEqual(await page.evaluate(() => FrobeEditor.edited()), ['n']);
  await page.click('.top [data-cut-to=OG]'); assert.deepEqual(await g('n'), og); assert.deepEqual(await page.evaluate(() => FrobeEditor.edited()), []); await page.click('[data-layer=other]'); assert.equal(await page.locator('#canvas .other').count(), 1);
  await page.click('#take'); assert.deepEqual((await g('n')).c, b.c); await page.click('#undo'); assert.deepEqual(await g('n'), og);
  await page.click('.top [data-cut-to=Punch]'); await page.click('#tosrc'); await page.waitForFunction(() => /Saved|Not saved/.test(document.querySelector('#msg').textContent), null, { timeout: 60000 }); assert.match(fs.readFileSync(path.join(tmp, 'sources/Frobe-Punch.ufo/glyphs/n.glif'), 'utf8'), new RegExp(`y="${b.c[0][0][1]}"`)); assert.deepEqual(await page.evaluate(() => FrobeEditor.edited()), []);
  const p = await browser.newPage(); await p.goto(`http://localhost:${port}/web/evidence.html?cut=Punch`); assert.ok((await p.evaluate(() => FROBE_FONTS.Punch.hand)).includes('n'), 'a redraw will keep it'); assert.equal(await p.textContent('#n .fit'), 'changed by hand'); assert.notEqual(await p.textContent('#m .fit'), 'changed by hand'); await p.close();
});
test('taking over works for letters built from parts too', opts, async () => {
  await page.click('.top [data-cut-to=OG]'); await page.evaluate(() => { location.hash = 'J'; }); await page.waitForTimeout(100); const og = await g('J'); assert.ok(og.k.length, 'J is built from parts');
  const drawn = cut => page.evaluate(cut => Frobe.resolve(FROBE_FONTS[cut].glyphs, 'J').map(c => c.map(p => [Math.round(p[0]), Math.round(p[1]), p[2]])), cut), pu = await drawn('Punch'); assert.notDeepEqual(await drawn('OG'), pu);
  await page.click('#take'); const t = await g('J'); assert.deepEqual(t.k, []); assert.deepEqual(t.c.map(c => c.map(p => [Math.round(p[0]), Math.round(p[1]), p[2]])), pu); await page.click('#undo'); assert.deepEqual(await g('J'), og);
});
test('the samples side by side on the specimen stay in their own cut', opts, async () => {
  const p = await browser.newPage(); for (const cut of ['OG', 'Punch']) { await p.goto(`http://localhost:${port}/web/index.html?cut=${cut}`); const L = await p.evaluate(() => [...document.querySelectorAll('.og, .pu')].map(e => [e.classList.contains('og') ? 'Frobe OG' : 'Frobe Punch', getComputedStyle(e).fontFamily])); assert.ok(L.length > 5); for (const [want, got] of L) assert.ok(got.includes(want), `${want}, not ${got}, with the switch on ${cut}`); }
  await p.close();
});
test('no errors in the console', opts, () => assert.deepEqual(errors, []));
