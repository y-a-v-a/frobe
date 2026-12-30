/* Glyph editor. State is one plain object of glyphs (see frobe.js for the format); every change goes through edit(), which feeds undo, autosave and the previews. */
(() => {
  const E = FROBE_EVIDENCE, KEYS = { OG: 'frobe.edits.v1', Punch: 'frobe.edits.punch.v1' }, $ = s => document.querySelector(s), clone = o => JSON.parse(JSON.stringify(o)), R = Math.round;
  const slim = g => ({ w: g.w, c: g.c, k: g.k }), same = (a, b) => JSON.stringify(slim(a)) === JSON.stringify(slim(b));
  /* two cuts, each with its own edits, undo steps and place in storage: F the font as built, G its glyphs as edited */
  const SET = Object.fromEntries(Cut.ALL.map(c => [c, { F: FROBE_FONTS[c], G: clone(FROBE_FONTS[c].glyphs), base: Frobe.fromBase64(FROBE_FONTS[c].otf), past: [], future: [] }])), names = SET.OG.F.order.filter(n => n !== '.notdef');
  let cut = Cut.now, { F, G, base, past, future } = SET[cut], cur = 'a', sel = new Set(), view = { x: 0, y: 0, k: .5 }, clip = null, layers = { print: true, fill: false, old: true, other: false, pts: true }, space = false, note = 0;

  /* ---- storage: only edited glyphs, in this browser ---- */
  const edited = () => names.filter(n => !same(G[n], F.glyphs[n]));
  const store = () => { try { const o = {}; for (const n of edited()) o[n] = slim(G[n]); Object.keys(o).length ? localStorage.setItem(KEYS[cut], JSON.stringify({ font: F.version, cut, glyphs: o })) : localStorage.removeItem(KEYS[cut]); } catch { /* private mode: edits live until the page closes */ } };
  const valid = g => g && Number.isFinite(g.w) && Array.isArray(g.c) && g.c.every(c => Array.isArray(c) && c.length > 1 && c.every(p => Array.isArray(p) && p.length === 3 && p.every(Number.isFinite) && p[2] >= 0 && p[2] <= 4)) && (!g.k || g.k.every(k => F.glyphs[k[0]] && k.length === 7 && k.slice(1).every(Number.isFinite)));
  const load = (data, G = SET[cut].G) => { let n = 0; for (const [name, g] of Object.entries(data?.glyphs || {})) if (Object.hasOwn(F.glyphs, name) && valid(g)) { Object.assign(G[name], { w: g.w, c: g.c, k: g.k || [] }); n++; } return n; };
  for (const c of Cut.ALL) try { load(JSON.parse(localStorage.getItem(KEYS[c])), SET[c].G); } catch { /* nothing usable stored */ }

  /* ---- contours as nodes: { x, y, s: smooth, i: handle in, o: handle out } ---- */
  const toNodes = c => { const s = Frobe.segments(c); return s.map((q, k) => { const a = c[q.from], prev = s[(k || s.length) - 1]; return { x: a[0], y: a[1], s: a[2] % 2 === 1, o: q.off.length ? q.p[1].slice(0, 2) : null, i: prev.off.length ? prev.p[2].slice(0, 2) : null }; }); };
  const fromNodes = ns => ns.flatMap((n, k) => {
    const prev = ns[(k || ns.length) - 1], next = ns[(k + 1) % ns.length], inCurve = prev.o || n.i, outCurve = n.o || next.i, out = [[n.x, n.y, (inCurve ? 1 : 3) + (n.s ? 0 : 1)]];
    if (outCurve) { const a = n.o || [n.x, n.y], b = next.i || [next.x, next.y]; out.push([a[0], a[1], 0], [b[0], b[1], 0]); } return out; });
  const round = c => c.map(p => [R(p[0]), R(p[1]), p[2]]);
  const key = (c, p) => c + ':' + p, parse = k => k.split(':').map(Number);
  /** Index of every on-curve point in the flat list produced by fromNodes. */
  const starts = c => c.flatMap((p, i) => p[2] ? [i] : []);

  /** One cubic through the run of segments a..b, keeping the end directions: least squares on the handle lengths. */
  const heal = (segs, d0, d1) => {
    const P = segs.flatMap(p => Array.from({ length: 24 }, (_, i) => Frobe.at(p, i / 24))); P.push(segs[segs.length - 1].at(-1).slice(0, 2)); const L = [0]; for (let i = 1; i < P.length; i++) L.push(L[i - 1] + Math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]));
    const A = P[0], B = P[P.length - 1], T = L.map(l => l / L[L.length - 1]), tot = L[L.length - 1]; let a = tot / 3, b = tot / 3;
    for (let it = 0; it < 6; it++) {
      let aa = 0, ab = 0, bb = 0, ra = 0, rb = 0;
      P.forEach((p, i) => { const t = T[i], s = 1 - t, b1 = 3 * s * s * t, b2 = 3 * s * t * t, x = p[0] - A[0] * (s * s * s + b1) - B[0] * (t * t * t + b2), y = p[1] - A[1] * (s * s * s + b1) - B[1] * (t * t * t + b2); aa += b1 * b1; bb += b2 * b2; ab += b1 * b2 * (d0[0] * d1[0] + d0[1] * d1[1]); ra += b1 * (d0[0] * x + d0[1] * y); rb += b2 * (d1[0] * x + d1[1] * y); });
      const det = aa * bb - ab * ab; if (Math.abs(det) > 1e-9) { a = (ra * bb - rb * ab) / det; b = (aa * rb - ab * ra) / det; } a = Math.min(Math.max(a, tot * .02), tot); b = Math.min(Math.max(b, tot * .02), tot);
      const q = [A, [A[0] + a * d0[0], A[1] + a * d0[1]], [B[0] + b * d1[0], B[1] + b * d1[1]], B];
      for (let i = 1; i < P.length - 1; i++) { let best = T[i], m = 1e9; for (let d = -4; d <= 4; d++) { const t = Math.min(1, Math.max(0, T[i] + d * .006)), z = Frobe.at(q, t), e = (z[0] - P[i][0]) ** 2 + (z[1] - P[i][1]) ** 2; if (e < m) { m = e; best = t; } } T[i] = best; }
    }
    return [[A[0] + a * d0[0], A[1] + a * d0[1]], [B[0] + b * d1[0], B[1] + b * d1[1]]];
  };
  const unit = (a, b) => { const l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; };

  /* ---- editing ---- */
  const changed = n => { store(); tile(n); for (const m of names) if (G[m].k.some(k => k[0] === n)) tile(m); context(); refont(); };
  /** Run fn on glyph n, record it for undo. tag merges a quick series of equal small steps. */
  const edit = (fn, tag = '', n = cur) => {
    const a = JSON.stringify(slim(G[n])); fn(G[n]); const b = JSON.stringify(slim(G[n])); if (a === b) return draw();
    push(n, a, b, tag); changed(n); draw();
  };
  const push = (n, a, b, tag) => { const last = past[past.length - 1], now = Date.now(); if (tag && last && last.tag === tag && last.n === n && now - last.t < 900) { last.b = b; last.t = now; } else past.push({ n, a, b, tag, t: now }); if (past.length > 400) past.shift(); future = []; };
  const step = (from, to, side) => { const h = from.pop(); if (!h) return; to.push(h); Object.assign(G[h.n], JSON.parse(h[side])); sel.clear(); if (cur !== h.n) open(h.n); changed(h.n); draw(); };
  const undo = () => step(past, future, 'a'), redo = () => step(future, past, 'b');
  const target = g => sel.size ? [...sel].map(parse).filter(([c, p]) => g.c[c]?.[p]) : g.c.flatMap((c, i) => c.map((_, j) => [i, j]));

  /** Move the selected points of `from` by dx, dy into `to`. Handles follow their point; a smooth point keeps its handles in line. */
  const move = (from, to, dx, dy, free) => {
    from.c.forEach((c, ci) => {
      const n = c.length, on = i => sel.has(key(ci, i)), hot = new Set(); c.forEach((p, i) => { if (on(i)) { hot.add(i); if (p[2]) for (const j of [(i + 1) % n, (i + n - 1) % n]) if (!c[j][2]) hot.add(j); } });
      to.c[ci] = c.map((p, i) => hot.has(i) ? [R(p[0] + dx), R(p[1] + dy), p[2]] : p.slice());
      if (!free) c.forEach((p, i) => {
        if (p[2] % 2 !== 1 || hot.has(i)) return; const a = (i + n - 1) % n, b = (i + 1) % n;
        for (const [m, o] of [[a, b], [b, a]]) if (hot.has(m) && !hot.has(o) && !c[m][2]) {
          const M = to.c[ci][m], O = c[o], d = unit(M, p); if (Math.hypot(M[0] - p[0], M[1] - p[1]) < 1) continue;
          if (!O[2]) { const l = Math.hypot(O[0] - p[0], O[1] - p[1]); to.c[ci][o] = [R(p[0] + d[0] * l), R(p[1] + d[1] * l), 0]; }
          else { const e = unit(O, p), t = Math.max(0, (M[0] - p[0]) * e[0] + (M[1] - p[1]) * e[1]); to.c[ci][m] = [R(p[0] + e[0] * t), R(p[1] + e[1] * t), 0]; }   // the other side is a straight line: slide along it
        }
      });
    });
  };
  const nudge = (dx, dy) => { if (!sel.size) return say('Select a point first'); edit(g => move(clone(g), g, dx, dy), 'nudge'); };
  const shiftAll = (g, d) => { g.c = g.c.map(c => c.map(p => [p[0] + d, p[1], p[2]])); g.k = g.k.map(k => [...k.slice(0, 5), k[5] + d, k[6]]); };
  const nodesSelected = g => { const m = new Map(); for (const [c, p] of [...sel].map(parse)) if (g.c[c]?.[p]?.[2]) { if (!m.has(c)) m.set(c, new Set()); m.get(c).add(starts(g.c[c]).indexOf(p)); } return m; };

  const toggleSmooth = only => edit(g => {
    const m = only ? new Map([[only[0], new Set([starts(g.c[only[0]]).indexOf(only[1])])]]) : nodesSelected(g); if (!m.size) return say('Select a point first');
    for (const [ci, set] of m) { const ns = toNodes(g.c[ci]); const make = ![...set].every(i => ns[i].s);
      for (const i of set) { const q = ns[i]; q.s = make; if (make && q.i && q.o) { const d = unit(q.i, q.o), li = Math.hypot(q.i[0] - q.x, q.i[1] - q.y), lo = Math.hypot(q.o[0] - q.x, q.o[1] - q.y); q.i = [q.x - d[0] * li, q.y - d[1] * li]; q.o = [q.x + d[0] * lo, q.y + d[1] * lo]; } }
      g.c[ci] = round(fromNodes(ns)); }
  });
  const straighten = () => edit(g => {
    let hit = 0; for (const [ci, set] of nodesSelected(g)) { const ns = toNodes(g.c[ci]); ns.forEach((a, i) => { const j = (i + 1) % ns.length, b = ns[j]; if (!set.has(i) || !set.has(j) || ns.length < 2) return; hit++; if (a.o || b.i) { a.o = b.i = null; } else { a.o = [a.x + (b.x - a.x) / 3, a.y + (b.y - a.y) / 3]; b.i = [b.x - (b.x - a.x) / 3, b.y - (b.y - a.y) / 3]; } }); g.c[ci] = round(fromNodes(ns)); }
    sel.clear(); if (!hit) say('Select both ends of a segment first');
  });
  const insert = (ci, si, t) => edit(g => {
    const ns = toNodes(g.c[ci]), a = ns[si], b = ns[(si + 1) % ns.length], p = Frobe.segments(g.c[ci])[si].p, mix = (u, v) => [u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t]; let q;
    if (p.length === 2) { const m = mix(p[0], p[1]); q = { x: m[0], y: m[1], s: true, i: null, o: null }; }
    else { const u = mix(p[0], p[1]), v = mix(p[1], p[2]), w = mix(p[2], p[3]), i = mix(u, v), o = mix(v, w), m = mix(i, o); a.o = u; b.i = w; q = { x: m[0], y: m[1], s: true, i, o }; }
    ns.splice(si + 1, 0, q); g.c[ci] = round(fromNodes(ns)); sel = new Set([key(ci, starts(g.c[ci])[si + 1])]);
  });
  const remove = () => edit(g => {
    const m = nodesSelected(g); if (!m.size) return say('Select a point first');
    for (const [ci, set] of [...m].sort((a, b) => b[0] - a[0])) {
      const c = g.c[ci], ns = toNodes(c), n = ns.length, keep = ns.map((_, i) => i).filter(i => !set.has(i)), S = Frobe.segments(c); if (keep.length < 2) { g.c.splice(ci, 1); continue; }
      const next = keep.map(i => ({ ...ns[i] }));
      keep.forEach((i, k) => { const j = keep[(k + 1) % keep.length], run = []; for (let q = i; q !== j; q = (q + 1) % n) run.push(S[q].p); if (run.length < 2) return; const A = next[k], B = next[(k + 1) % keep.length];
        if (run.every(p => p.length === 2)) { A.o = B.i = null; return; } const d0 = unit([A.x, A.y], A.o || ns[(i + 1) % n].i || [B.x, B.y]), d1 = unit([B.x, B.y], B.i || ns[(j + n - 1) % n].o || [A.x, A.y]); [A.o, B.i] = heal(run, d0, d1); });
      g.c[ci] = round(fromNodes(next));
    } sel.clear();
  });
  const transform = () => { const sx = +$('#sx').value / 100 || 1, sy = +$('#sy').value / 100 || 1, a = +$('#rot').value * Math.PI / 180, cs = Math.cos(a), sn = Math.sin(a);
    edit(g => { if (!g.c.length) return say('Detach the parts first'); const T = target(g), xs = T.map(([c, p]) => g.c[c][p][0]), ys = T.map(([c, p]) => g.c[c][p][1]), cx = (Math.min(...xs) + Math.max(...xs)) / 2, cy = sel.size ? (Math.min(...ys) + Math.max(...ys)) / 2 : 0, whole = !sel.size, w0 = g.w, b0 = Frobe.bounds(g.c);
      for (const [c, p] of T) { const q = g.c[c][p], x = (q[0] - cx) * sx, y = (q[1] - cy) * sy; g.c[c][p] = [R(cx + x * cs - y * sn), R(cy + x * sn + y * cs), q[2]]; }
      if (whole) { const b = Frobe.bounds(g.c); shiftAll(g, R(b0[0] - b[0])); g.w = R(w0 + (b[2] - b[0]) - (b0[2] - b0[0])); } }); $('#sx').value = $('#sy').value = 100; $('#rot').value = 0; };
  const copy = () => { const g = G[cur], cs = new Set([...sel].map(k => parse(k)[0])), src = Frobe.resolve(G, cur); clip = clone(cs.size ? g.c.filter((_, i) => cs.has(i)) : src); $('#paste').disabled = !clip.length; say(`${clip.length} contour${clip.length === 1 ? '' : 's'} copied`); };
  const paste = () => { if (!clip?.length) return; edit(g => { const at = g.c.length; g.c.push(...clone(clip).map(round)); sel = new Set(clip.flatMap((c, i) => c.map((_, j) => key(at + i, j)))); }); };
  const reverseSel = () => edit(g => { const cs = new Set([...sel].map(k => parse(k)[0])); g.c = g.c.map((c, i) => !cs.size || cs.has(i) ? Frobe.reverse(c) : c); sel.clear(); });
  const take = () => { const shape = S => ({ w: S[cur].w, c: Frobe.resolve(S, cur).map(round) }), b = shape(SET[Cut.other].G); if (JSON.stringify(shape(G)) === JSON.stringify(b)) return say(`The same in ${Cut.other}`); sel.clear(); edit(g => Object.assign(g, clone(b), { k: [] })); say(`Outline taken from ${Cut.other}`); };
  const detach = () => edit(g => { g.c = Frobe.resolve(G, cur).map(round); g.k = []; });

  /* ---- drawing ---- */
  const svg = $('#canvas'), X = x => view.x + x * view.k, Y = y => view.y - y * view.k, unX = x => (x - view.x) / view.k, unY = y => (view.y - y) / view.k;
  const fit = () => { const b = svg.getBoundingClientRect(), w = Math.max(G[cur].w, 240); view.k = Math.min(b.height / 1130, b.width / (w + 220)); view.x = b.width / 2 - w / 2 * view.k; view.y = b.height * .5 + 200 * view.k; draw(); };
  const zoom = (f, cx, cy) => { const b = svg.getBoundingClientRect(); cx ??= b.width / 2; cy ??= b.height / 2; const k = Math.min(12, Math.max(.08, view.k * f)), r = k / view.k; view = { k, x: cx - (cx - view.x) * r, y: cy - (cy - view.y) * r }; draw(); };
  let box = null;
  const draw = () => {
    const g = G[cur], e = E[cur], all = Frobe.resolve(G, cur), W = svg.clientWidth, tr = `translate(${view.x} ${view.y}) scale(${view.k} ${-view.k})`, H = svg.clientHeight, out = [], mod = !same(g, F.glyphs[cur]);
    for (const [v, t] of [[F.asc, 'body'], [F.H, 'H'], [F.x, 'x'], [0, 'base'], [F.desc, 'body']]) out.push(`<path class="metric" d="M0 ${Y(v)}H${W}"/><text x="${t === 'body' ? 6 : W - 6}" y="${Y(v) - 4}" text-anchor="${t === 'body' ? 'start' : 'end'}">${t} ${v}</text>`);
    out.push(`<g class="${layers.fill ? 'filled' : ''}">`); if (layers.print && e.img) out.push(`<image class="print" href="img/avg/${e.file}.webp" transform="translate(${view.x} ${view.y}) scale(${view.k})" x="${e.img[0]}" y="${-e.img[1]}" width="${e.img[2]}" height="${e.img[3]}" preserveAspectRatio="none"/>`);
    if (layers.fill) out.push(`<path class="fill" transform="${tr}" d="${Frobe.path(all)}"/>`); out.push('</g>');
    if (g.k.length) out.push(`<path class="comp" transform="${tr}" d="${Frobe.path(all.slice(g.c.length))}"/>`);
    if (layers.old && mod) out.push(`<path class="old" transform="${tr}" d="${Frobe.path(Frobe.resolve(F.glyphs, cur))}"/>`);
    if (layers.other) out.push(`<path class="other" transform="${tr}" d="${Frobe.path(Frobe.resolve(SET[Cut.other].G, cur))}"/>`);
    if (!layers.fill || layers.pts) out.push(`<path class="line" transform="${tr}" d="${Frobe.path(all)}"/>`);
    for (const [s, v] of [['l', 0], ['r', g.w]]) out.push(`<path class="side" d="M${X(v)} 0V${H}"/><path class="grab" data-side="${s}" d="M${X(v)} 0V${H}"/>`);
    if (layers.pts) g.c.forEach((c, ci) => {
      Frobe.segments(c).forEach((s, si) => out.push(`<path class="seg" data-seg="${ci}:${si}" transform="${tr}" d="M${s.p[0].slice(0, 2)}${s.p.length === 2 ? 'L' + s.p[1].slice(0, 2) : 'C' + s.p.slice(1).map(p => p.slice(0, 2)).join(' ')}"/>`));
      const n = c.length, near = i => sel.has(key(ci, i)), show = i => view.k > 1.3 || near(i) || near((i + 1) % n) || near((i + n - 1) % n) || near((i + 2) % n) && !c[(i + 1) % n][2] || near((i + n - 2) % n) && !c[(i + n - 1) % n][2];
      c.forEach((p, i) => { if (p[2] || !show(i)) return; const j = c[(i + n - 1) % n][2] ? (i + n - 1) % n : (i + 1) % n; out.push(`<path class="h" d="M${X(c[j][0])} ${Y(c[j][1])}L${X(p[0])} ${Y(p[1])}"/>`); });
      c.forEach((p, i) => { if (!p[2] && !show(i)) return; const x = X(p[0]), y = Y(p[1]), k = key(ci, i), on = sel.has(k) ? ' on' : ''; out.push(p[2] ? (p[2] % 2 ? `<circle class="pt${on}" cx="${x}" cy="${y}" r="4"/>` : `<rect class="pt${on}" x="${x - 4}" y="${y - 4}" width="8" height="8"/>`) : `<circle class="pt off${on}" cx="${x}" cy="${y}" r="3"/>`, `<circle class="hit" data-p="${k}" cx="${x}" cy="${y}" r="9"/>`); });
    });
    if (box) out.push(`<rect class="box" x="${Math.min(box[0], box[2])}" y="${Math.min(box[1], box[3])}" width="${Math.abs(box[2] - box[0])}" height="${Math.abs(box[3] - box[1])}"/>`);
    svg.innerHTML = out.join(''); panel(all, mod);
  };
  const setv = (id, v) => { const e = $(id); if (document.activeElement !== e) e.value = v; e.disabled = v === ''; };
  const panel = (all, mod) => {
    const g = G[cur], b = Frobe.bounds(all), e = E[cur], P = [...sel].map(parse), one = P.length === 1 ? g.c[P[0][0]][P[0][1]] : null;
    setv('#lsb', b ? R(b[0]) : ''); setv('#wid', g.w); setv('#rsb', b ? R(g.w - b[2]) : ''); setv('#px', one ? one[0] : ''); setv('#py', one ? one[1] : ''); $('#selh').textContent = P.length ? (one ? (one[2] ? 'Point' : 'Handle') : `${P.length} points`) : 'Selection'; for (const i of ['#smooth', '#straight', '#del']) $(i).disabled = !P.length;
    $('#seen').textContent = e.s && e.avg ? `Average of ${e.avg} prints, accurate to ± ${e.err}.` : e.note ? `Assembled: ${e.note}.` : ''; $('#undo').disabled = !past.length; $('#redo').disabled = !future.length; $('#revert').disabled = !mod; $('#name').textContent = cur;
    const used = names.filter(n => G[n].k.some(k => k[0] === cur)); $('#comp').hidden = !g.k.length && !used.length; $('#detach').hidden = !g.k.length;
    $('#compt').innerHTML = (g.k.length ? `This letter follows ${[...new Set(g.k.map(k => k[0]))].map(n => `<a href="#${n}">${n}</a>`).join(', ')}. Edit that one, or detach.` : '') + (used.length ? `${g.k.length ? '<br>' : ''}Changes here also show in ${used.map(n => `<a href="#${n}">${n}</a>`).join(', ')}.` : '');
  };
  const say = t => { $('#msg').innerHTML = '<span></span>'; $('#msg span').textContent = t; clearTimeout(note); note = setTimeout(() => { $('#msg').textContent = ''; }, 3500); };

  /* ---- pointer ---- */
  let drag = null; const fingers = new Map(), here = e => { const b = svg.getBoundingClientRect(); return [e.clientX - b.left, e.clientY - b.top]; };
  const drop = () => { if (!drag) return; const d = drag; drag = null; if (d.a) { const b = JSON.stringify(slim(G[cur])); if (b !== d.a) { push(cur, d.a, b, ''); changed(cur); } } box = null; draw(); };
  /** Double click, told from two quick presses: the canvas is redrawn in between, so browsers send no dblclick. Handles may lie over the outline, hence the search for the nearest spot on it. */
  let tap = { t: -1e9, x: 0, y: 0 }; const twice = (e, x, y) => {
    const p = e.target.dataset?.p; if (p) { const [c, i] = parse(p); if (G[cur].c[c][i][2]) return toggleSmooth([c, i]); }
    const u = [unX(x), unY(y)]; let best = [64 / view.k ** 2]; G[cur].c.forEach((c, ci) => Frobe.segments(c).forEach((s, si) => { for (let i = 1; i < 200; i++) { const z = Frobe.at(s.p, i / 200), d = (z[0] - u[0]) ** 2 + (z[1] - u[1]) ** 2; if (d < best[0]) best = [d, ci, si, i / 200]; } })); if (best.length > 1) insert(...best.slice(1));
  };
  for (const t of ['pointerdown', 'keydown']) addEventListener(t, e => { if (t === 'keydown' || !svg.contains(e.target)) tap.t = -1e9; }, true);
  svg.addEventListener('pointerdown', e => {
    svg.focus({ preventScroll: true }); svg.setPointerCapture(e.pointerId); const [x, y] = here(e); fingers.set(e.pointerId, [x, y]);
    if (fingers.size === 2) { if (drag?.a) Object.assign(G[cur], JSON.parse(drag.a)); box = null; const [p, q] = [...fingers.values()]; drag = { t: 'pinch', d: Math.hypot(p[0] - q[0], p[1] - q[1]), m: [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2] }; return; }
    if (e.button === 1 || e.button === 2 || space) { drag = { t: 'pan', x, y, v: { ...view } }; return; }
    if (e.timeStamp - tap.t < 400 && Math.hypot(x - tap.x, y - tap.y) < 6) { tap.t = -1e9; drag = null; return twice(e, x, y); } tap = { t: e.timeStamp, x, y };
    const p = e.target.dataset?.p, s = e.target.dataset?.side, q = e.target.dataset?.seg, a = JSON.stringify(slim(G[cur])), from = clone(slim(G[cur]));
    if (p) { if (e.shiftKey && sel.has(p)) sel.delete(p); else if (!sel.has(p)) { if (!e.shiftKey) sel.clear(); sel.add(p); } drag = { t: 'move', x, y, a, from }; }
    else if (s) drag = { t: 'side', s, x, a, from };
    else if (q) { const [ci, si] = parse(q), g = Frobe.segments(G[cur].c[ci])[si]; if (!e.shiftKey) sel.clear(); sel.add(key(ci, g.from)); sel.add(key(ci, g.i)); drag = { t: 'move', x, y, a, from }; }
    else drag = { t: 'box', x, y, had: e.shiftKey ? new Set(sel) : new Set() };
    draw();
  });
  svg.addEventListener('pointermove', e => {
    if (!drag) return; const [x, y] = here(e); if (fingers.has(e.pointerId)) fingers.set(e.pointerId, [x, y]);
    if (drag.t === 'pinch') { if (fingers.size < 2) return; const [p, q] = [...fingers.values()], d = Math.hypot(p[0] - q[0], p[1] - q[1]), m = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2]; view.x += m[0] - drag.m[0]; view.y += m[1] - drag.m[1]; const f = d / drag.d; drag.d = d; drag.m = m; return zoom(f, ...m); }
    if (drag.t === 'pan') { view.x = drag.v.x + x - drag.x; view.y = drag.v.y + y - drag.y; return draw(); }
    if (drag.t === 'box') { box = [drag.x, drag.y, x, y]; sel = new Set(drag.had); const [x0, x1] = [unX(Math.min(x, drag.x)), unX(Math.max(x, drag.x))], [y0, y1] = [unY(Math.max(y, drag.y)), unY(Math.min(y, drag.y))]; G[cur].c.forEach((c, i) => c.forEach((p, j) => { if (p[2] && p[0] >= x0 && p[0] <= x1 && p[1] >= y0 && p[1] <= y1) sel.add(key(i, j)); })); return draw(); }
    let dx = R((x - drag.x) / view.k), dy = -R((y - drag.y) / view.k); const g = G[cur];
    if (drag.t === 'side') { Object.assign(g, clone(drag.from)); if (drag.s === 'r') g.w = Math.max(0, R(drag.from.w + dx)); else { shiftAll(g, -dx); g.w = Math.max(0, R(drag.from.w - dx)); } }
    else { if (Math.hypot(x - drag.x, y - drag.y) < 3 && !drag.on) return; drag.on = true; tap.t = -1e9; if (e.shiftKey) Math.abs(dx) > Math.abs(dy) ? dy = 0 : dx = 0; move(drag.from, g, dx, dy, e.altKey); }
    draw(); context();
  });
  const up = e => { fingers.delete(e.pointerId); if (drag?.t === 'pinch' && fingers.size) return; drop(); }; svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up); svg.addEventListener('contextmenu', e => e.preventDefault());
  svg.addEventListener('wheel', e => { e.preventDefault(); const m = e.deltaMode ? 20 : 1; if (e.ctrlKey || e.metaKey) zoom(Math.exp(-e.deltaY * m * .008), ...here(e)); else { view.x -= e.deltaX * m; view.y -= e.deltaY * m; draw(); } }, { passive: false });

  /* ---- keys ---- */
  const typing = () => /^(INPUT|TEXTAREA|SELECT)$/.test(document.activeElement?.tagName); let held = null;
  addEventListener('keydown', e => {
    const mod = e.metaKey || e.ctrlKey, k = e.key.toLowerCase(); if (typing()) return;
    const onButton = /^(BUTTON|SUMMARY|A)$/.test(document.activeElement?.tagName), go = f => { e.preventDefault(); f(); };
    if (mod && k === 'z') return go(e.shiftKey ? redo : undo); if (mod && k === 'y') return go(redo); if (mod && k === 'a') return go(selectAll); if (mod && k === 'c' && !String(getSelection())) return go(copy); if (mod && k === 'v') return go(paste); if (mod || e.altKey && !k.startsWith('arrow')) return;
    const d = e.shiftKey ? 10 : 1, A = { arrowleft: [-d, 0], arrowright: [d, 0], arrowup: [0, d], arrowdown: [0, -d] }[k]; if (A) return go(() => nudge(...A));
    if (k === 'delete' || k === 'backspace') return go(remove); if (k === 'escape') return go(() => { sel.clear(); draw(); }); if (k === ' ' && !onButton) { e.preventDefault(); space = true; svg.classList.add('pan'); return; }
    if (k === '0') return go(fit); if (k === '+' || k === '=') return go(() => zoom(1.25)); if (k === '-') return go(() => zoom(.8)); if (k === ',' || k === '.') return go(() => { const i = names.indexOf(cur) + (k === ',' ? -1 : 1); open(names[(i + names.length) % names.length], true); });
    if (k === 'p' && !held) return go(() => { held = { ...layers }; layers = { print: false, fill: true, old: false, other: false, pts: false }; draw(); });
    if (k === 'tab' && document.activeElement === svg && sel.size) return go(() => { const L = G[cur].c.flatMap((c, i) => c.flatMap((p, j) => p[2] ? [key(i, j)] : [])), i = L.indexOf([...sel][0]); sel = new Set([L[(i + (e.shiftKey ? L.length - 1 : 1)) % L.length]]); draw(); });
  });
  addEventListener('keyup', e => { if (e.key === ' ') { space = false; svg.classList.remove('pan'); } if (e.key.toLowerCase() === 'p' && held) { layers = held; held = null; draw(); } }); addEventListener('blur', () => { space = false; if (held) { layers = held; held = null; draw(); } });
  const selectAll = () => { sel = new Set(G[cur].c.flatMap((c, i) => c.flatMap((p, j) => p[2] ? [key(i, j)] : []))); draw(); };

  /* ---- list ---- */
  const icon = n => { const g = G[n]; return `<svg viewBox="${g.w ? 0 : -300} -760 ${g.w || 300} 1080" aria-hidden="true"><path transform="scale(1 -1)" d="${Frobe.path(Frobe.resolve(G, n))}"/></svg>`; };
  const tiles = new Map(names.map(n => { const b = document.createElement('button'); b.type = 'button'; b.title = n; b.setAttribute('aria-label', n); if (!E[n].s) b.className = 'add'; b.onclick = () => { location.hash = n; }; return [n, b]; }));
  const tile = n => { const b = tiles.get(n); if (!b) return; b.innerHTML = icon(n); b.classList.toggle('mod', !same(G[n], F.glyphs[n])); }; names.forEach(tile); $('#tiles').append(...tiles.values());
  const filter = () => { const q = $('#find').value.trim(), s = $('#show').value, cp = /^u\+[0-9a-f]+$/i.test(q) ? parseInt(q.slice(2), 16) : [...q].length === 1 ? q.codePointAt(0) : 0; for (const [n, b] of tiles) b.hidden = !((!q || n === q || (cp ? F.glyphs[n].u.includes(cp) : n.toLowerCase().includes(q.toLowerCase()))) && (s === 'all' || (s === 'mod' ? b.classList.contains('mod') : E[n].s === (s === 'found')))); }; $('#find').oninput = $('#show').onchange = filter;
  const open = (n, scroll) => { if (!G[n] || n === '.notdef') return; cur = n; sel.clear(); for (const [m, b] of tiles) b.setAttribute('aria-current', m === n); if (scroll !== false) { const b = tiles.get(n), l = $('#list'), r = b.getBoundingClientRect(), q = l.getBoundingClientRect(); if (r.top < q.top + 90 || r.bottom > q.bottom) l.scrollTop += r.top - q.top - q.height / 2; } if (decodeURIComponent(location.hash.slice(1)) !== n) history.replaceState(null, '', '#' + n); fit(); context(); };
  addEventListener('hashchange', () => { const n = decodeURIComponent(location.hash.slice(1)); if (n !== cur) open(n); });

  /* ---- previews ---- */
  const context = () => { const up = /^[A-Z]/.test(cur) || /^(one|two|three|four|five|six|seven|eight|nine|zero)$/.test(cur), sc = /\.sc(\.alt)?$/.test(cur), [a, b] = up ? ['H', 'O'] : sc ? ['h.sc', 'o.sc'] : ['n', 'o'], run = [a, a, cur, a, b, cur, b, cur, cur]; let x = 0; const s = run.map(n => { const t = `<path class="${n === cur ? 'me' : ''}" transform="translate(${x} 0) scale(1 -1)" d="${Frobe.path(Frobe.resolve(G, n))}"/>`; x += G[n].w; return t; }).join(''); const c = $('#ctx'); c.setAttribute('viewBox', `0 -760 ${Math.max(x, 1)} 1080`); c.innerHTML = s; };
  const TXT = 'frobe.text', T = $('#try'); let face = null, timer = 0, turn = 0; const feats = { ss01: true, ss02: false, ss07: false };
  const refont = () => { clearTimeout(timer); timer = setTimeout(async () => { const id = ++turn; try { const f = new FontFace('FrobeEdit' + id, Frobe.buildOTF(G, F.order, base).buffer); await f.load(); if (id !== turn) return; document.fonts.add(f); T.style.fontFamily = `FrobeEdit${id}, var(--face), serif`; if (face) { const old = face; setTimeout(() => document.fonts.delete(old), 300); } face = f; T.dataset.font = id; } catch (e) { say('The preview font failed: ' + e.message); } }, 140); };
  const style = () => { T.style.fontFeatureSettings = Object.entries(feats).map(([k, v]) => `"${k}" ${+v}`).join(','); document.querySelectorAll('#feats button').forEach(b => b.setAttribute('aria-pressed', feats[b.dataset.f])); };
  $('#feats').insertAdjacentHTML('beforeend', '<button type="button" data-f="ss01">Spelling of 1516</button><button type="button" data-f="ss02">Contractions</button><button type="button" data-f="ss07">J and U of 1569</button><input id="tsize" type="range" min="14" max="120" value="44" aria-label="Text size">'); $('#feats').onclick = e => { const f = e.target.dataset.f; if (f) { feats[f] = !feats[f]; style(); } }; $('#tsize').oninput = e => { T.style.fontSize = e.target.value + 'px'; };
  T.value = 'Quisquis igitur amas veram Theologiam, lege, cognosce, ac deinde judica.'; try { T.value = localStorage.getItem(TXT) || T.value; } catch { /* keep the default */ } T.oninput = () => { try { localStorage.setItem(TXT, T.value); } catch { /* fine */ } }; style();

  /* ---- the other cut ---- */
  const labels = () => { const b = document.querySelector('[data-layer=other]'); b.textContent = Cut.other; b.title = `Show the outline of ${Cut.other}`; $('#take').textContent = `Take outline from ${Cut.other}`; };
  Cut.on(c => { Object.assign(SET[cut], { past, future }); cut = c; ({ F, G, base, past, future } = SET[c]); sel.clear(); labels(); names.forEach(tile); filter(); draw(); context(); if (edited().length) refont(); else { clearTimeout(timer); turn++; T.style.fontFamily = ''; } }); labels();

  /* ---- controls ---- */
  const on = (id, f) => { $(id).addEventListener('click', f); }; on('#undo', undo); on('#redo', redo); on('#fit', fit); on('#in', () => zoom(1.3)); on('#out', () => zoom(1 / 1.3)); on('#smooth', () => toggleSmooth()); on('#straight', straighten); on('#del', remove); on('#all', selectAll); on('#copy', copy); on('#paste', paste); on('#apply', transform); on('#flip', reverseSel); on('#take', take); on('#detach', detach); $('#paste').disabled = true;
  on('#revert', () => { sel.clear(); edit(g => Object.assign(g, clone(slim(F.glyphs[cur])))); });
  document.querySelectorAll('[data-layer]').forEach(b => { const l = b.dataset.layer; b.setAttribute('aria-pressed', layers[l]); b.onclick = () => { layers[l] = !layers[l]; b.setAttribute('aria-pressed', layers[l]); draw(); }; });
  const field = (id, f) => { const el = $(id); el.addEventListener('change', () => { const v = Number(el.value); if (el.value !== '' && Number.isFinite(v)) f(R(v)); }); el.addEventListener('keydown', e => { if (e.key === 'Enter') { el.dispatchEvent(new Event('change')); svg.focus(); } }); };
  field('#lsb', v => edit(g => { const d = v - R(Frobe.bounds(Frobe.resolve(G, cur))[0]); shiftAll(g, d); g.w = Math.max(0, g.w + d); })); field('#wid', v => edit(g => { g.w = Math.max(0, v); })); field('#rsb', v => edit(g => { g.w = Math.max(0, R(Frobe.bounds(Frobe.resolve(G, cur))[2]) + v); }));
  for (const [id, i] of [['#px', 0], ['#py', 1]]) field(id, v => { if (sel.size !== 1) return; const [c, p] = parse([...sel][0]), d = v - G[cur].c[c][p][i]; edit(g => move(clone(g), g, i ? 0 : d, i ? d : 0)); });

  /* ---- files ---- */
  const save = async (name, data) => {
    const blob = new Blob([data], { type: name.endsWith('.json') ? 'application/json' : 'application/octet-stream' });
    if (window.claude?.use) { const d = await window.claude.use('downloads'); if (d) { try { await d.save({ filename: name, data: blob }); say(`${name} saved`); } catch { say('Not saved'); } return; } }
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); say(`${name} exported`);
  };
  const EXPORT = { otf: () => save(`Frobe-${cut}.otf`, Frobe.buildOTF(G, F.order, base)), woff: async () => save(`Frobe-${cut}.woff`, await Frobe.toWOFF(Frobe.buildOTF(G, F.order, base))), ufo: () => save(`Frobe-${cut}.ufo.zip`, Frobe.ufoZip(G, F)), json: () => { const o = {}; for (const n of edited()) o[n] = slim(G[n]); return save(`frobe-${cut.toLowerCase()}-edits.json`, JSON.stringify({ font: F.version, cut, glyphs: o }, null, 1)); },
    reset: () => { const b = $('[data-x=reset]'), n = edited().length; if (!n) return say('There are no edits'); if (!b.dataset.sure) { b.dataset.sure = 1; b.textContent = `Really drop ${n} edited letter${n === 1 ? '' : 's'}?`; setTimeout(() => { delete b.dataset.sure; b.textContent = 'Drop all edits'; }, 4000); return true; } for (const m of names) Object.assign(G[m], clone(slim(F.glyphs[m]))); past = []; future = []; sel.clear(); names.forEach(tile); delete b.dataset.sure; b.textContent = 'Drop all edits'; changed(cur); draw(); } };
  document.querySelectorAll('[data-x]').forEach(b => { b.onclick = async () => { if (await EXPORT[b.dataset.x]() !== true) $('#menu').open = false; }; });
  $('#file').onchange = async e => { const f = e.target.files[0]; if (!f) return; try { const d = JSON.parse(await f.text()); Cut.choose(d.cut || 'OG'); const n = load(d); past = []; future = []; sel.clear(); names.forEach(tile); changed(cur); draw(); say(`${n} edited letter${n === 1 ? '' : 's'} loaded`); } catch { say('That is not a file of Frobe edits'); } e.target.value = ''; $('#menu').open = false; };

  /* ---- local server (node web/serve.mjs): write edits back into the UFO and rebuild ---- */
  if (/^(localhost|127\.0\.0\.1|\[::1\])$/.test(location.hostname)) fetch('/api/status').then(r => r.ok && r.json()).then(s => {
    if (!s?.frobe) return; const b = $('#tosrc'); b.hidden = false;
    b.onclick = async () => { const L = edited(), c = cut, f = SET[c]; if (!L.length) return say('There are no edits to save'); b.disabled = true; say(`Saving ${L.length} letter${L.length === 1 ? '' : 's'}…`);
      try { const r = await fetch('/api/save', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ cut, glyphs: Object.fromEntries(L.map(n => [n, Frobe.glif(n, f.G[n])])) }) }), j = await r.json(); if (!r.ok) throw Error(j.error); for (const n of L) f.F.glyphs[n] = clone(f.G[n]); if (cut === c) store(); else localStorage.removeItem(KEYS[c]); names.forEach(tile); draw(); say(j.built ? 'Saved to sources and fonts rebuilt' : 'Saved to sources. ' + j.note); } catch (e) { say('Not saved: ' + e.message); } b.disabled = false; };
  }).catch(() => { /* plain file server */ });

  new ResizeObserver(() => { if (!drag) draw(); }).observe(svg); const n = decodeURIComponent(location.hash.slice(1)); open(names.includes(n) ? n : 'a'); if (edited().length) refont();
  window.FrobeEditor = { get glyphs() { return G; }, get cut() { return cut; }, open, edited, get selection() { return [...sel]; }, get view() { return { ...view }; } };
})();
