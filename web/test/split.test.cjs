// node --test web/test/split.test.cjs   The word Regina on the first page, with the border you can move: by finger, mouse and keyboard, in Chromium (needs Playwright).
const test = require('node:test'), assert = require('node:assert'), path = require('node:path'), { pathToFileURL } = require('node:url');
let chromium; try { ({ chromium } = require('playwright')); } catch { /* skipped below */ }
const opts = { skip: !chromium }, url = String(pathToFileURL(path.join(__dirname, '..', 'index.html'))); let browser;
test.before(async () => { if (chromium) browser = await chromium.launch(); });
test.after(() => browser?.close());

const open = async phone => { const c = await browser.newContext(phone ? { viewport: { width: 390, height: 780 }, hasTouch: true, isMobile: true } : { viewport: { width: 1280, height: 900 } }), page = await c.newPage(); await page.goto(url); await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => { const r = document.querySelector('#split').getBoundingClientRect(); scrollTo(0, r.top + scrollY - 200); }); const box = await page.locator('#split').boundingBox(), at = () => page.evaluate(() => parseFloat(document.querySelector('#split').style.getPropertyValue('--at')));
  return { page, box, at, near: async (x, what) => { const v = await at(); assert.ok(Math.abs(v - x) < 1.5, `${what}: border at ${v}, expected ${x}`); } }; };
/** One finger along a line of points, given as parts of the picture. */
const swipe = async (page, box, ...pts) => { const t = await page.context().newCDPSession(page), p = ([x, y]) => [{ x: box.x + box.width * x, y: box.y + box.height * y }]; await t.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: p(pts[0]) });
  for (let i = 1; i < pts.length; i++) for (let k = 1; k <= 8; k++) await t.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: p(pts[i].map((v, j) => pts[i - 1][j] + (v - pts[i - 1][j]) * k / 8)) }); await t.send('Input.dispatchTouchEvent', { type: 'touchEnd', touchPoints: [] }); await page.waitForTimeout(80); };

test('a finger moves the border from the round handle, and from any other spot', opts, async () => {
  const { page, box, near } = await open(true); await swipe(page, box, [.5, .88], [.2, .88]); await near(20, 'handle to the left'); await swipe(page, box, [.2, .88], [.8, .84]); await near(80, 'and back');
  await swipe(page, box, [.4, .2], [.65, .25]); await near(65, 'from the word itself'); await swipe(page, box, [.3, .5]); await near(30, 'a tap'); await swipe(page, box, [.3, .5], [.99, .5]); await near(99, 'to the edge');
});
test('the picture does not lean on the slider of the browser: Safari on a phone moves one by its thumb only, and here that is out of sight', opts, async () => {
  const { page } = await open(true); assert.deepEqual(await page.evaluate(() => { const r = document.querySelector('#split').getBoundingClientRect(); return [.1, .5, .9].flatMap(x => [.1, .5, .9].map(y => document.elementFromPoint(r.left + r.width * x, r.top + r.height * y).tagName)).filter(t => t === 'INPUT'); }), []);
});
test('a finger that goes up or down scrolls the page and leaves the border alone', opts, async () => {
  const { page, box, near } = await open(true), y = await page.evaluate(() => scrollY); await swipe(page, box, [.25, .9], [.27, -.6]); await near(50, 'after a scroll'); assert.ok(await page.evaluate(() => scrollY) > y + 60, 'the page scrolled');
});
test('the mouse drags and clicks, also when it leaves the picture; after that the arrow keys work', opts, async () => {
  const { page, box, at, near } = await open(false), to = (x, y) => page.mouse.move(box.x + box.width * x, box.y + box.height * y); await to(.5, .5); await page.mouse.down(); await to(.3, .4); await near(30, 'drag'); await to(.7, 1.2); await near(70, 'outside'); await page.mouse.up(); await to(.1, .5); await near(70, 'released');
  await page.mouse.click(box.x + box.width * .4, box.y + box.height * .5); await near(40, 'click'); const ring = () => page.evaluate(() => getComputedStyle(document.querySelector('#split i'), '::after').outlineStyle); assert.equal(await ring(), 'none', 'no ring for the mouse'); const v = await at(); await page.keyboard.press('ArrowRight'); assert.ok(await at() > v, 'arrow key'); assert.equal(await ring(), 'solid', 'a ring for the keyboard');
});
