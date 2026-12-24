/* NODE_PATH=$(npm root -g) node tools/site/video.cjs [seconds ...]   Makes docs/frobe-video.mp4, 1080 x 1350, 30 pictures per second, no sound.
 * With seconds as arguments it only writes those pictures, to work/video/at-*.png. Needs Playwright, ffmpeg and the pictures of tools/site/video.py.
 * Everything in it is real: photographs and ink from the book, text set in the font, and the editor of web/ driven by a mouse. */
const { chromium } = require('playwright'), fs = require('node:fs'), path = require('node:path'), { pathToFileURL } = require('node:url'), { execFileSync } = require('node:child_process');
const root = path.join(__dirname, '../..'), tmp = path.join(root, 'work/video'), W = 1080, H = 1350, FPS = 30, url = f => pathToFileURL(path.join(root, f)).href;
/* the shots: name and seconds */
const SHOTS = [['page', 2.6], ['stack', 5.0], ['plate', 3.6], ['tail', 3.6], ['spelling', 2.8], ['tongues', 3.4], ['editor', 2.8], ['end', 2.6]], ALL = SHOTS.reduce((s, a) => s + a[1], 0), EDIT = Math.round(Object.fromEntries(SHOTS).editor * FPS);

/* runs in the page: draws the picture of moment t on the canvas */
function prepare({ SHOTS, EDIT, steps, base }) {
  const W = 1080, H = 1350, TOP = 900, F = FROBE_FONTS.OG.glyphs, J = FROBE_JOHN, RED = '#ff2818', BLUE = '#00b4e6', INK = '#0b0b0c', c = document.querySelector('canvas').getContext('2d'), outline = n => new Path2D(Frobe.path(Frobe.resolve(F, n)));
  const clamp = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v)), part = (t, a, b) => clamp((t - a) / (b - a)), ease = u => 1 - (1 - u) ** 4, both = u => u < .5 ? 4 * u ** 3 : 1 - (2 - 2 * u) ** 3 / 2, img = {};
  const load = async (k, src) => { const i = new Image(); i.src = src; await i.decode(); img[k] = i; };
  const box = (x, y, w, h, f) => { c.fillStyle = f; c.fillRect(x, y, w, h); }, put = (s, x, y, size, f, font = '"Frobe OG"') => { c.font = `${size}px ${font}`; c.fillStyle = f; c.fillText(s, x, y); return c.measureText(s).width; };
  /* caption: lines [text, moment it comes in] on a ground of one color */
  const caption = (t, ground, ink, lines) => { box(0, TOP, W, H - TOP, ground); lines.forEach(([s, a], i) => { const u = a ? ease(part(t, a, a + .35)) : 1; if (!a || t >= a) { c.globalAlpha = u; put(s, 60, TOP + 138 + i * 118 + (1 - u) * 30, 108, ink); c.globalAlpha = 1; } }); };
  const small = (s, f) => put(s, 62, H - 62, 34, f, getComputedStyle(document.body).fontFamily), G = (x, y) => [540 + (x - 221) * 900 / 1010, 450 - (y - 62) * 900 / 1010], glyph = (n, x, y, k, paint) => { c.save(); c.translate(x, y); c.scale(k, -k); paint(outline(n)); c.restore(); };
  let title;
  const draw = {
    page(t) { const z = 1080 / (1090 - 330 * both(part(t, -.6, 3))), cx = 40, cy = 30; c.drawImage(img.photo, -cx * z, -cy * z, J.w * z, J.h * z); caption(t, RED, INK, [['A book from 1516,', 0], ['turned into a font', 0]]); small('Erasmus, Novum Instrumentum omne, Johann Froben, Basel', INK); },
    stack(t) {
      const u = part(t, .25, 2.7), i = Math.round(u ** 1.5 * (steps.length - 1)), d = part(t, 3, 4.1); c.drawImage(img[`g${steps[i]}`], 0, 0);
      const [x, y] = G(0, 0), k = 900 / 1010; if (d > 0) { c.globalAlpha = .8 * ease(part(t, 2.95, 3.35)); box(0, 0, W, TOP, '#fff'); c.globalAlpha = 1; c.save(); c.globalCompositeOperation = 'multiply'; c.drawImage(img.g360, 0, 0); c.restore(); c.globalAlpha = .55 * ease(part(t, 2.95, 3.35)); box(0, 0, W, TOP, '#fff'); c.globalAlpha = 1;
        glyph('g', x, y, k, p => { c.lineWidth = 6 / k; c.strokeStyle = BLUE; c.setLineDash([3200 * both(d), 9999]); c.stroke(p); c.setLineDash([]); c.globalAlpha = ease(part(t, 4.05, 4.4)); c.fillStyle = BLUE; c.fill(p); c.globalAlpha = 1; });
        const dots = F.g.c.flatMap(q => q.filter(p => p[2])); dots.forEach((p, j) => { const [a, b] = G(p[0], p[1]); if (j / dots.length < both(d)) { c.beginPath(); c.arc(a, b, 7, 0, 7); c.fillStyle = '#fff'; c.fill(); c.lineWidth = 3.5; c.strokeStyle = INK; c.stroke(); } }); }
      caption(t, INK, '#fff', [[steps[i] === 1 ? 'One g, printed once' : `One g, printed ${steps[i]} times`, 0], ['The blots cancel out,', 1.9], ['the letter stays', 3]]);
    },
    plate(t) {
      const z = 1080 / 800, cx = 40, cy = 28, u = both(part(t, .9, 2.2)), off = [(1 - u) * 30, (1 - u) * 21]; box(0, 0, W, TOP, '#fff'); c.save(); c.beginPath(); c.rect(0, 0, W, TOP); c.clip(); c.scale(z, z); c.translate(-cx, -cy); c.drawImage(img.ink, 0, 0, J.w, J.h); c.globalCompositeOperation = 'multiply';
      for (const l of J.lines.slice(0, 11)) for (const [s, x, y] of l) put(s, x + off[0], y + off[1], J.size, BLUE); c.restore(); caption(t, BLUE, INK, [['Red is the ink,', 0], ['blue is the font,', .5], ['black is both', 2]]);
    },
    /* the O slides over the Q, bowl on bowl; then the Q goes, and the stump of its tail is left at the foot of the O */
    tail(t) {
      const all = Frobe.bounds(F.Q.c), k = Math.min(760 / (all[3] - all[1]), 960 / (all[2] - all[0])), big = n => Frobe.bounds(F[n].c.filter((q, i) => i && q.length > 8)), q = big('Q'), o = big('O'), x = 540 - (all[0] + all[2]) / 2 * k, y = 450 + (all[1] + all[3]) / 2 * k, u = both(part(t, .5, 1.5)), v = ease(part(t, 2.1, 2.6));
      box(0, 0, W, TOP, RED); c.save(); c.beginPath(); c.rect(0, 0, W, TOP); c.clip(); c.globalAlpha = 1 - v; glyph('Q', x, y, k, p => { c.fillStyle = '#fff'; c.fill(p); }); c.globalAlpha = 1; glyph('O', x + (q[0] - o[0]) * k + (1 - u) * 1000, y - (q[1] - o[1]) * k, k, p => { c.fillStyle = INK; c.fill(p); }); c.restore();
      caption(t, INK, '#fff', [['The O is a Q', 0], ['that lost its tail.', .5], ['The stump is still there', 2.1]]);
    },
    spelling(t) {
      const old = t > 1.2, size = 196; box(0, 0, W, TOP, '#fff'); [['Qui', 's', 'quis igitur'], ['amas ', 'v', 'eram'], ['Theologiam,'], ['lege, cogno', 's', 'ce']].forEach((l, i) => { let x = 60; l.forEach((s, j) => { const m = j === 1; x += put(m && old ? { s: 'ſ', v: 'u' }[s] : s, x, 206 + i * 200, size * .94, m && old ? RED : INK); }); });
      caption(t, RED, INK, [['Spelling of today', 0], ['or of 1516', 1.2]]);
    },
    tongues(t) {
      const L = ['Festina lente', 'Hâte-toi lentement', 'Apresúrate despacio', 'Śpiesz się powoli', 'Spěchej pomalu', 'Ponáhľaj sa pomaly', 'Lassan járj, tovább érsz', 'Grăbește-te încet', 'Skynda långsamt', 'Flýttu þér hægt', 'Steidzies lēnām', 'Skubėk lėtai'], n = Math.floor(1 + part(t, .1, 2.5) * 11); box(0, 0, W, TOP, '#fff');
      L.slice(0, n).forEach((s, i) => put(s, 60, 72 + i * 73, 70, i === n - 1 && t < 2.65 ? RED : INK)); caption(t, INK, '#fff', [['One adage', 0], [`in ${n} language${n > 1 ? 's' : ''},`, 0], ['567 glyphs', 1.5]]);
    },
    editor(t) { c.drawImage(img[`e${clamp(Math.floor(t * 30), 0, EDIT - 1)}`], 0, 0, W, TOP); caption(t, BLUE, INK, [['Change any letter', 0], ['in the glyph editor', .3]]); },
    end(t) {
      box(0, 0, W, H, '#fff'); const u = both(part(t, .15, 1.1)), k = .47, x0 = (W - 2042 * k) / 2 - 4, y0 = 590; c.save(); c.filter = 'url(#crisp)'; c.drawImage(title.canvas, 0, 0); c.restore(); c.save(); c.globalCompositeOperation = 'multiply'; let x = x0 + 56 - 44 * u; for (const n of 'Frobe') { glyph(n, x, y0 + 38 - 29 * u, k, p => { c.fillStyle = BLUE; c.fill(p); }); x += F[n].w * k; } c.restore();
      caption(t, INK, '#fff', [['Free and open source', 0], ['y-a-v-a.github.io/frobe', 0]]); small('Opus 5.6 and Vincent Bruijn, December 2026', '#a5a5ab');
    },
  };
  window.ready = (async () => {
    await document.fonts.load('80px "Frobe OG"'); await document.fonts.ready; await Promise.all([load('photo', 'img/john-photo.jpg'), load('ink', 'img/john-ink.webp'), ...steps.map(n => load(`g${n}`, `${base}/g-${String(n).padStart(3, '0')}.jpg`)), ...Array.from({ length: EDIT }, (_, i) => load(`e${i}`, `${base}/e-${i}.png`))]);
    /* Frobe in letters cut from the page, as in tools/site/social.cjs */
    title = new OffscreenCanvas(W, TOP).getContext('2d'); const k = .47, z = k * 1000 / J.size, y = 590, wide = s => { c.font = `${J.size * 10}px "Frobe OG"`; return c.measureText(s).width / 10; }; let x = (W - 2042 * k) / 2 - 4;
    for (const [n, [l, word, at]] of Object.entries({ F: [8, 'comp̃henderunt.Fuit', 16], r: [19, 'receperunt', 0], o: [2, 'Hoc', 1], b: [8, 'bræ', 0], e: [3, 'erat', 0] })) {
      const [, wx, wy] = J.lines[l].find(w => w[0] === word), gx = wx + wide(word.slice(0, word.indexOf(n, at - 1))), b = Frobe.bounds(F[n].c), l0 = b[0] / 1000 * J.size - 1.5, r0 = b[2] / 1000 * J.size + ('Fr'.includes(n) ? -.4 : 1.5), t0 = b[3] / 1000 * J.size + 4;
      title.drawImage(img.ink, (gx + l0) * img.ink.width / J.w, (wy - t0) * img.ink.height / J.h, (r0 - l0) * img.ink.width / J.w, (t0 + 5) * img.ink.height / J.h, x + l0 * z, y - t0 * z, (r0 - l0) * z, (t0 + 5) * z); x += F[n].w * k;
    }
  })();
  window.frame = t => { let i = 0; while (i < SHOTS.length - 1 && t >= SHOTS[i][1] - 1e-6) t -= SHOTS[i++][1]; c.clearRect(0, 0, W, H); draw[SHOTS[i][0]](t); return c.canvas.toDataURL('image/png').slice(22); };
}

/* the real editor: a box around the top of the l, then the top is dragged aside and back */
async function editor(b) {
  const p = await b.newPage({ viewport: { width: 864, height: 720 }, deviceScaleFactor: 1.25, colorScheme: 'light' }); await p.goto(`${url('web/editor.html')}#l`); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(500);
  await p.evaluate(() => { const s = document.createElement('div'); s.id = 'mouse'; s.style.cssText = 'position:fixed;z-index:99;pointer-events:none;left:0;top:0'; s.innerHTML = '<svg width="34" height="42" viewBox="0 0 17 21"><path d="M1 1v15l3.6-3.3 2.4 5.8 2.7-1.1-2.4-5.6h5z" fill="#0b0b0c" stroke="#fff" stroke-width="1.2"/></svg>'; document.body.append(s); });
  const at = [[0, 330, 113], [.2, 356, 113], [.65, 445, 204, 'box'], [.9, 415, 127], [1.5, 478, 140, 'drag'], [2.1, 372, 138, 'drag'], [2.6, 440, 118, 'drag'], [9, 440, 118, 'drag']], soft = u => u * u * (3 - 2 * u); let held = '';
  for (let i = 0; i < EDIT; i++) {
    const t = i / FPS, j = at.findIndex(a => a[0] > t), [a, z] = [at[j - 1], at[j]], u = soft((t - a[0]) / (z[0] - a[0])), x = a[1] + (z[1] - a[1]) * u, y = a[2] + (z[2] - a[2]) * u, want = z[3] || '';
    if (want !== held) { await p.mouse.move(a[1], a[2]); if (held) await p.mouse.up(); if (want) await p.mouse.down(); held = want; }
    await p.mouse.move(x, y); await p.evaluate(([x, y]) => { document.querySelector('#mouse').style.transform = `translate(${x - 2}px, ${y - 2}px)`; }, [x, y]); await p.screenshot({ path: path.join(tmp, `e-${i}.png`) });
  }
  await p.close();
}

(async () => {
  const only = process.argv.slice(2).map(Number), steps = JSON.parse(fs.readFileSync(path.join(tmp, 'steps.json'))), html = path.join(tmp, 'video.html'), n = Math.round(ALL * FPS), b = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  if (ALL > 27) throw new Error(`${ALL} seconds is too long`);
  fs.writeFileSync(html, `<!DOCTYPE html><meta charset="utf-8"><base href="${url('web')}/"><link rel="stylesheet" href="style.css"><p style="font-family:'Frobe OG'">a</p><canvas width="${W}" height="${H}"></canvas><svg width="0" height="0"><filter id="crisp" x="0" y="0" width="100%" height="100%"><feGaussianBlur stdDeviation="2.2"/><feComponentTransfer><feFuncA type="linear" slope="5" intercept="-1.9"/></feComponentTransfer></filter></svg><script src="data/font-og.js"></script><script src="data/john.js"></script><script src="js/frobe.js"></script>`);
  try {
    await editor(b); const todo = only.length ? only.map(t => [`at-${t}`, t]) : Array.from({ length: n }, (_, i) => [`f-${String(i).padStart(4, '0')}`, i / FPS]), crew = only.length ? 1 : 3;
    await Promise.all(Array.from({ length: crew }, async (_, k) => {
      const p = await b.newPage({ viewport: { width: W, height: H }, colorScheme: 'light' }); p.on('pageerror', e => { throw e; }); await p.goto(pathToFileURL(html).href); await p.evaluate(prepare, { SHOTS, EDIT, steps, base: pathToFileURL(tmp).href }); await p.evaluate(() => window.ready);
      for (let i = k; i < todo.length; i += crew) fs.writeFileSync(path.join(tmp, `${todo[i][0]}.png`), Buffer.from(await p.evaluate(t => window.frame(t), todo[i][1]), 'base64'));
    }));
  } finally { await b.close(); }
  if (only.length) return; const out = path.join(root, 'docs/frobe-video.mp4');
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(tmp, 'f-%04d.png'), '-frames:v', String(n), '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'slow', '-crf', '17', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-movflags', '+faststart', out], { stdio: 'inherit' });
  console.log(path.relative(root, out), n / FPS, 'seconds,', Math.round(fs.statSync(out).size / 1024), 'KB');
})();
