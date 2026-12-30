#!/usr/bin/env node
/* node tools/site/favicon.mjs   Puts the F of the font, white on red, as an inline SVG icon into every page. Run again after changing the F. */
import { readFile, writeFile } from 'node:fs/promises'; import path from 'node:path'; import { fileURLToPath } from 'node:url'; import vm from 'node:vm';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), read = f => readFile(path.join(root, f), 'utf8'), box = {}; box.window = box;
vm.runInNewContext(`${await read('web/data/font-og.js')}\n${await read('web/js/frobe.js')}\nthis.F = window.FROBE_FONTS.OG; this.lib = Frobe;`, box);
const S = 64, pad = 6, c = box.lib.resolve(box.F.glyphs, 'F'), [x0, y0, x1, y1] = box.lib.bounds(c), k = (S - 2 * pad) / (y1 - y0), dx = (S - (x1 - x0) * k) / 2 - x0 * k, dy = S - pad + y0 * k;
const d = box.lib.path(c.map(q => q.map(([x, y, t]) => [x * k + dx, dy - y * k, t]))).replace(/\d+\.\d+/g, n => +(+n).toFixed(1));      // in the 64 x 64 of the icon
const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 ${S} ${S}'><path fill='#ff2818' d='M0 0h${S}v${S}H0z'/><path fill='#fff' d='${d}'/></svg>`, link = `<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,${svg.replace(/#/g, '%23').replace(/</g, '%3C').replace(/>/g, '%3E')}">`;
for (const f of ['index.html', 'web/index.html', 'web/use.html', 'web/making.html', 'web/evidence.html', 'web/editor.html']) { const h = await read(f); await writeFile(path.join(root, f), h.replace(/<link rel="icon"[^>]*>\n/, '').replace(/(<title>.*<\/title>\n)/, (_, t) => `${t}${link}\n`)); }
console.log(link.length, 'characters\n' + svg);
