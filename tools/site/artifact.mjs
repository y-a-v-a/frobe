#!/usr/bin/env node
/* node tools/site/artifact.mjs outdir   Copies web/ and fonts/ into one folder that can be published as a claude.ai artifact.
 * There, pages live in a sandbox: no moving between pages, no plain downloads. So index.html becomes a frame that shows one of the
 * five pages, and a few lines in each page (inner.js) pass links and files to it. The pages themselves stay as they are. */
import { cp, mkdir, readFile, readdir, rm, writeFile } from 'node:fs/promises'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '../..'), out = path.resolve(process.argv[2] || 'artifact'), PAGES = { specimen: 'index', use: 'use', making: 'making', evidence: 'evidence', editor: 'editor' };
await rm(out, { recursive: true, force: true }); await mkdir(out, { recursive: true });
for (const d of ['data', 'img', 'js']) await cp(path.join(root, 'web', d), path.join(out, d), { recursive: true });
await cp(path.join(root, 'fonts'), path.join(out, 'fonts'), { recursive: true }); await rm(path.join(out, 'img/overlay.png'), { force: true }); for (const c of ['og', 'punch']) await cp(path.join(root, `docs/sheet-${c}.png`), path.join(out, `img/sheet-${c}.png`)); await cp(path.join(root, 'LICENSE'), path.join(out, 'LICENSE.txt'));
// the 300 small pictures of letters go into six scripts, so that the whole thing is a few dozen files
const packs = []; for (const d of ['avg', 'seen', 'greek']) { const L = (await readdir(path.join(out, 'img', d))).sort(); for (const half of [0, 1]) { const o = {}; for (const f of L.filter((_, i) => i % 2 === half)) o[f.slice(0, -5)] = 'data:image/webp;base64,' + (await readFile(path.join(out, 'img', d, f))).toString('base64'); packs.push(`data/${d}-${half + 1}.js`); await writeFile(path.join(out, packs.at(-1)), `(window.FROBE_IMG ??= {}).${d} = { ...window.FROBE_IMG.${d}, ...${JSON.stringify(o)} };\n`); } await rm(path.join(out, 'img', d), { recursive: true }); }
const inline = s => s.replace(/img\/(avg|seen|greek)\/([^"`']+?)\.webp/g, (_, d, name) => `\${FROBE_IMG.${d}[\`${name}\`]}`);
await writeFile(path.join(out, 'js/editor.js'), inline(await readFile(path.join(out, 'js/editor.js'), 'utf8')));
await writeFile(path.join(out, 'style.css'), (await readFile(path.join(root, 'web/style.css'), 'utf8')).replaceAll('../fonts/', 'fonts/'));
for (const [to, from] of Object.entries(PAGES)) await writeFile(path.join(out, to + '.html'), inline(await readFile(path.join(root, 'web', from + '.html'), 'utf8')).replace('<script src="data/font-og.js">', (to === 'specimen' ? '' : packs.map(p => `<script src="${p}"></script>`).join('')) + '<script src="data/font-og.js">').replaceAll('../fonts/', 'fonts/').replaceAll('../docs/', 'img/').replace('<link rel="stylesheet"', '<script src="inner.js"></script>\n<link rel="stylesheet"'));

await writeFile(path.join(out, 'inner.js'), `/* Runs inside each page: hands links between pages and files to save to the frame around it. */
{ const wait = new Map(); let n = 0;
  const save = (filename, data) => new Promise((ok, no) => { wait.set(++n, [ok, no]); parent.postMessage({ save: n, filename, data }, '*'); });
  window.claude = { use: async name => name === 'downloads' ? { save: o => save(o.filename, o.data) } : null };
  addEventListener('message', e => { if (e.source !== parent) return; const d = e.data || {}; if (d.saved) { const w = wait.get(d.saved); wait.delete(d.saved); w?.[d.ok ? 0 : 1](); } if ('theme' in d) { if (d.theme) document.documentElement.dataset.theme = d.theme; else delete document.documentElement.dataset.theme; } });
  addEventListener('click', async e => { const a = e.target.closest?.('a[href]'); if (!a) return; const h = a.getAttribute('href'), m = h.match(/^(index|use|making|evidence|editor)\\.html(?:#(.*))?$/);
    if (m) { e.preventDefault(); parent.postMessage({ go: m[1] === 'index' ? 'specimen' : m[1], glyph: m[2] || '' }, '*'); }
    else if (a.hasAttribute('download')) { e.preventDefault(); const t = a.textContent; try { await save(h.split('/').pop(), await (await fetch(h)).blob()); } catch { a.textContent = 'Not saved'; setTimeout(() => { a.textContent = t; }, 2500); } } }, true);
  parent.postMessage({ ready: true }, '*'); }
`);
const search = (await readFile(path.join(root, 'web/index.html'), 'utf8')).match(/<meta name="claude:search"[^>]*>/)[0].replace(/">$/, ' Also the opening of the New Testament set as a modern book in English and Dutch, the first articles of the Universal Declaration of Human Rights, two playful sheets with adages of Erasmus, and a glyph editor with export.">');
await writeFile(path.join(out, 'index.html'), `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Frobe, the type of Johann Froben</title>
${search}
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>:root { color-scheme: light dark } html, body { margin: 0; height: 100%; background: light-dark(#fff, #0b0b0c) } iframe { display: block; border: 0; width: 100%; height: 100vh; height: 100dvh }</style>
</head>
<body>
<iframe id="page" title="Frobe"></iframe>
<script>
{ const f = document.getElementById('page'), PAGES = ['specimen', 'use', 'making', 'evidence', 'editor']; let now = '';
  const theme = () => f.contentWindow?.postMessage({ theme: document.documentElement.dataset.theme || '' }, '*');
  const show = (p, glyph = '') => { now = p; f.title = 'Frobe: ' + p; f.src = p + '.html' + (glyph ? '#' + glyph : ''); };
  const route = () => { const h = location.hash.slice(1), p = PAGES.includes(h) ? h : 'specimen'; if (p !== now) show(p); };
  addEventListener('hashchange', route); new MutationObserver(theme).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  addEventListener('message', async e => { if (e.source !== f.contentWindow) return; const d = e.data || {};
    if (d.ready) theme();
    if (PAGES.includes(d.go)) { show(d.go, String(d.glyph).replace(/[^\\w.%-]/g, '')); try { location.hash = d.go; } catch { /* the page still changes */ } }
    if (d.save) { let ok = false; try { const s = await window.claude?.use('downloads'); if (s) { await s.save({ filename: String(d.filename), data: d.data }); ok = true; } } catch { /* declined */ } f.contentWindow.postMessage({ saved: d.save, ok }, '*'); } });
  route(); }
</script>
</body>
</html>
`);
console.log(out);
