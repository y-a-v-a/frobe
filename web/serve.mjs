#!/usr/bin/env node
/* node web/serve.mjs [port]   Serves the pages on this computer only and lets the editor write glyphs back into sources/Frobe-OG.ufo and sources/Frobe-Punch.ufo.
 * After each save it runs tools/draw/build.py and tools/site/web_font.py for that cut if Python has the packages in requirements-fonts.txt. No dependencies. */
import { createServer } from 'node:http'; import { readFile, writeFile, rename, stat } from 'node:fs/promises'; import { execFile } from 'node:child_process'; import { fileURLToPath } from 'node:url'; import path from 'node:path';
const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..'), port = +process.argv[2] || 1516, CUTS = Object.fromEntries(['OG', 'Punch'].map(c => [c, path.join(root, `sources/Frobe-${c}.ufo/glyphs`)]));
const TYPE = { html: 'text/html; charset=utf-8', css: 'text/css', js: 'text/javascript; charset=utf-8', json: 'application/json', webp: 'image/webp', jpg: 'image/jpeg', png: 'image/png', mp4: 'video/mp4', woff2: 'font/woff2', otf: 'font/otf', ttf: 'font/ttf', md: 'text/plain; charset=utf-8' };
const run = (...a) => new Promise(ok => execFile('python3', a, { cwd: root, timeout: 180000 }, (e, out, err) => ok({ ok: !e, text: (err || out).trim().split('\n').pop() })));
const json = (res, code, o) => { res.writeHead(code, { 'content-type': 'application/json', 'cache-control': 'no-store' }); res.end(JSON.stringify(o)); };
/** glyph name -> file, from the UFO itself, so a request can never name a path. */
const contents = async ufo => Object.fromEntries([...(await readFile(path.join(ufo, 'contents.plist'), 'utf8')).matchAll(/<key>([^<]+)<\/key>\s*<string>([^<]+)<\/string>/g)].map(m => [m[1], m[2]]));
let queue = Promise.resolve();
const save = async body => {
  const { cut, glyphs } = JSON.parse(body); if (!Object.hasOwn(CUTS, cut)) throw Error('unknown cut'); const ufo = CUTS[cut], files = await contents(ufo), list = Object.entries(glyphs || {}); if (!list.length) throw Error('nothing to save');
  for (const [n, xml] of list) if (!Object.hasOwn(files, n) || path.basename(files[n]) !== files[n] || typeof xml !== 'string' || !xml.startsWith(`<?xml version='1.0' encoding='UTF-8'?>\n<glyph name="${n}" format="2">`) || /<!(DOCTYPE|ENTITY)/i.test(xml)) throw Error('unknown glyph ' + n);
  for (const [n, xml] of list) { const f = path.join(ufo, files[n]); await writeFile(f + '.new', xml); await rename(f + '.new', f); }
  const b = await run('tools/draw/build.py', cut), w = b.ok ? await run('tools/site/web_font.py', cut) : b; return { saved: list.length, built: w.ok, note: w.ok ? '' : 'Fonts were not rebuilt: ' + w.text };
};
createServer(async (req, res) => {
  const host = (req.headers.host || '').replace(/:\d+$/, ''), url = new URL(req.url, 'http://localhost'); if (!['localhost', '127.0.0.1', '[::1]'].includes(host)) return json(res, 403, { error: 'local use only' });
  if (url.pathname === '/api/status') return json(res, 200, { frobe: true });
  if (url.pathname === '/api/save') {
    const origin = req.headers.origin; if (req.method !== 'POST' || req.headers['content-type'] !== 'application/json' || !origin || new URL(origin).host !== req.headers.host) return json(res, 403, { error: 'not allowed' });
    let body = ''; for await (const c of req) { body += c; if (body.length > 8e6) return json(res, 413, { error: 'too large' }); }
    const job = queue.then(() => save(body)); queue = job.catch(() => {}); try { json(res, 200, await job); } catch (e) { json(res, 400, { error: e.message }); } return;
  }
  if (url.pathname === '/') { res.writeHead(302, { location: '/web/index.html' }); return res.end(); }
  let f; try { f = path.normalize(path.join(root, decodeURIComponent(url.pathname))); } catch { return json(res, 400, { error: 'bad path' }); }
  if (!['web', 'fonts', 'docs'].some(d => f.startsWith(path.join(root, d) + path.sep)) && f !== path.join(root, 'PROGRESS.md')) return json(res, 404, { error: 'not found' });
  try { if (!(await stat(f)).isFile()) throw 0; const d = await readFile(f); res.writeHead(200, { 'content-type': TYPE[path.extname(f).slice(1)] || 'application/octet-stream', 'cache-control': 'no-cache' }); res.end(d); } catch { json(res, 404, { error: 'not found' }); }
}).listen(port, '127.0.0.1', () => console.log(`Frobe on http://localhost:${port}/web/index.html\nEditor  http://localhost:${port}/web/editor.html`));
