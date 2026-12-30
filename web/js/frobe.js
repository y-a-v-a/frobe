/* Frobe core: outlines, and writers for OTF, WOFF and UFO. No dependencies; runs in the browser and in Node.
 *
 * A glyph is { w: advance width, u: [code points], c: contours, k: components, f: glif file name, m: mark color }.
 * A contour is a closed list of points [x, y, t] as in UFO:
 *   t = 0 handle, 1 smooth curve point, 2 corner curve point, 3 smooth line point, 4 corner line point.
 * A component is [base, xx, xy, yx, yy, dx, dy].
 */
const Frobe = (() => {
  const on = p => p[2] > 0;
  const isLine = p => p[2] > 2;

  /* ---- geometry ---- */
  const transform = (contour, [a, b, c, d, e, f]) => {
    const out = contour.map(([x, y, t]) => [a * x + c * y + e, b * x + d * y + f, t]);
    return a * d - b * c < 0 ? reverse(out) : out;
  };

  /** All contours of a glyph with its components drawn in place. */
  const resolve = (glyphs, name, depth = 0) => {
    const g = glyphs[name];
    if (!g || depth > 5) return [];
    return [...g.c, ...(g.k || []).flatMap(([base, ...m]) => resolve(glyphs, base, depth + 1).map(c => transform(c, m)))];
  };

  /** Segments of a closed contour: { i: index of the end point, p: [p0, p3] | [p0, c1, c2, p3], from: index of the start point }. */
  const segments = contour => {
    const n = contour.length, first = contour.findIndex(on), out = [];
    if (first < 0) return out;
    let from = first, off = [];
    for (let k = 1; k <= n; k++) {
      const i = (first + k) % n, p = contour[i];
      if (!on(p)) { off.push(i); continue; }
      const a = contour[from];
      out.push(isLine(p) || off.length < 2 ? { from, i, off: [], p: [a, p] } : { from, i, off, p: [a, contour[off[0]], contour[off[off.length - 1]], p] });
      from = i; off = [];
    }
    return out;
  };

  /** Reverse direction. In UFO the point type belongs to the segment that ends in the point, so types move along. */
  const reverse = contour => {
    const segs = segments(contour); if (!segs.length) return contour.slice();
    const out = [];
    for (let k = segs.length - 1; k >= 0; k--) {
      const s = segs[k], end = contour[s.from], smooth = end[2] % 2 === 1, line = s.off.length === 0;
      if (!line) out.push([s.p[2][0], s.p[2][1], 0], [s.p[1][0], s.p[1][1], 0]);
      out.push([end[0], end[1], line ? (smooth ? 3 : 4) : (smooth ? 1 : 2)]);
    }
    return out;
  };

  const num = v => +v.toFixed(2);
  const path = contours => contours.map(c => {
    const s = segments(c); if (!s.length) return '';
    return `M${num(s[0].p[0][0])} ${num(s[0].p[0][1])}` + s.map(({ p }) => p.length === 2 ? `L${num(p[1][0])} ${num(p[1][1])}`
      : `C${num(p[1][0])} ${num(p[1][1])} ${num(p[2][0])} ${num(p[2][1])} ${num(p[3][0])} ${num(p[3][1])}`).join('') + 'Z';
  }).join('');

  const at = (p, t) => {
    const u = 1 - t;
    if (p.length === 2) return [u * p[0][0] + t * p[1][0], u * p[0][1] + t * p[1][1]];
    const a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t;
    return [a * p[0][0] + b * p[1][0] + c * p[2][0] + d * p[3][0], a * p[0][1] + b * p[1][1] + c * p[2][1] + d * p[3][1]];
  };

  /** Exact bounding box [xMin, yMin, xMax, yMax], or null for an empty glyph. */
  const bounds = contours => {
    let b = null;
    const add = (x, y) => { b = b ? [Math.min(b[0], x), Math.min(b[1], y), Math.max(b[2], x), Math.max(b[3], y)] : [x, y, x, y]; };
    for (const c of contours) for (const { p } of segments(c)) {
      add(p[0][0], p[0][1]); add(p[p.length - 1][0], p[p.length - 1][1]);
      if (p.length === 4) for (const k of [0, 1]) {
        const [q0, q1, q2, q3] = p.map(q => q[k]), a = -q0 + 3 * q1 - 3 * q2 + q3, h = 2 * (q0 - 2 * q1 + q2), d = q1 - q0;
        const roots = Math.abs(a) < 1e-9 ? [-d / h] : (r => r < 0 ? [] : [(-h + Math.sqrt(r)) / (2 * a), (-h - Math.sqrt(r)) / (2 * a)])(h * h - 4 * a * d);
        for (const t of roots) if (t > 0 && t < 1) add(...at(p, t));
      }
    }
    return b;
  };

  /* ---- bytes ---- */
  const cat = parts => {
    const out = new Uint8Array(parts.reduce((n, p) => n + p.length, 0)); let o = 0;
    for (const p of parts) { out.set(p, o); o += p.length; }
    return out;
  };
  const u16 = v => [v >> 8 & 255, v & 255], u32 = v => [v >>> 24, v >>> 16 & 255, v >>> 8 & 255, v & 255];
  const view = b => new DataView(b.buffer, b.byteOffset, b.byteLength);
  const fromBase64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

  /* ---- CFF ---- */
  const cffInt = v => v >= -107 && v <= 107 ? [v + 139] : v >= 108 && v <= 1131 ? [(v - 108 >> 8) + 247, v - 108 & 255] : v >= -1131 && v <= -108 ? [(-v - 108 >> 8) + 251, -v - 108 & 255] : [28, v >> 8 & 255, v & 255];
  const cffLong = v => [29, ...u32(v)];

  /** Type 2 charstring: width, then the contours, with runs of lines and curves packed together. */
  const charstring = (contours, width) => {
    const out = []; let x = 0, y = 0, w = [Math.round(width)], run = [], op = 0;
    const flush = () => { if (run.length) out.push(...run.flatMap(cffInt), op); run = []; };
    const add = (o, args) => { if (o !== op || run.length + args.length > 48) flush(); op = o; run.push(...args); };
    for (const c of contours) {
      const s = segments(c); if (!s.length) continue;
      const r = p => { const X = Math.round(p[0]), Y = Math.round(p[1]), d = [X - x, Y - y]; x = X; y = Y; return d; };
      flush(); out.push(...w.flatMap(cffInt), ...r(s[0].p[0]).flatMap(cffInt), 21); w = [];
      s.forEach(({ p }, k) => { if (p.length === 4) add(8, [...r(p[1]), ...r(p[2]), ...r(p[3])]); else if (k < s.length - 1 || Math.round(p[1][0]) !== x || Math.round(p[1][1]) !== y) add(5, r(p[1])); });
    }
    flush(); out.push(...w.flatMap(cffInt), 14);
    return Uint8Array.from(out);
  };

  const readIndex = (b, o) => {
    const n = b[o] << 8 | b[o + 1]; if (!n) return { end: o + 2, items: [], raw: b.slice(o, o + 2) };
    const z = b[o + 2], at = i => { let v = 0; for (let k = 0; k < z; k++) v = v * 256 + b[o + 3 + i * z + k]; return v; }, base = o + 2 + (n + 1) * z, items = [];
    for (let i = 0; i < n; i++) items.push(b.slice(base + at(i), base + at(i + 1)));
    const end = base + at(n); return { end, items, raw: b.slice(o, end) };
  };
  const writeIndex = items => {
    if (!items.length) return Uint8Array.of(0, 0);
    const off = [1]; for (const i of items) off.push(off[off.length - 1] + i.length);
    const z = off[off.length - 1] < 65536 ? 2 : 4;
    return cat([Uint8Array.from([...u16(items.length), z, ...off.flatMap(z === 2 ? u16 : u32)]), ...items]);
  };
  /** DICT data as a list of [operator, raw operand bytes]. */
  const readDict = b => {
    const out = []; let start = 0, i = 0;
    while (i < b.length) {
      const v = b[i];
      if (v <= 21) { const op = v === 12 ? 1200 + b[i + 1] : v; out.push([op, b.slice(start, i)]); i += v === 12 ? 2 : 1; start = i; }
      else if (v === 28) i += 3; else if (v === 29) i += 5;
      else if (v === 30) { i++; while ((b[i] & 15) !== 15 && b[i] >> 4 !== 15) i++; i++; }
      else i += v >= 247 ? 2 : 1;
    }
    return out;
  };
  const writeDict = d => Uint8Array.from(d.flatMap(([op, a]) => [...a, ...(op >= 1200 ? [12, op - 1200] : [op])]));
  const dictInt = b => b[0] === 28 ? (b[1] << 8 | b[2]) << 16 >> 16 : b[0] === 29 ? b[1] << 24 | b[2] << 16 | b[3] << 8 | b[4] : b[0] <= 246 ? b[0] - 139 : b[0] <= 250 ? (b[0] - 247) * 256 + b[1] + 108 : -(b[0] - 251) * 256 - b[1] - 108;

  const readCharset = (b, o, n) => {                                        // -> SID of every glyph but .notdef
    const out = [], f = b[o++]; if (f === 0) for (let i = 1; i < n; i++, o += 2) out.push(b[o] << 8 | b[o + 1]);
    else while (out.length < n - 1) { let s = b[o] << 8 | b[o + 1], left = f === 1 ? b[o + 2] : b[o + 2] << 8 | b[o + 3]; o += f === 1 ? 3 : 4; for (; left >= 0; left--) out.push(s++); }
    return out;
  };

  /** New CFF table: names, strings and hints of the old one, all charstrings new. */
  const buildCFF = (old, strings, bbox) => {
    const name = readIndex(old, old[2]), top = readIndex(old, name.end), str = readIndex(old, top.end), gsubr = Uint8Array.of(0, 0);
    const d = new Map(readDict(top.items[0])), n = strings.length, charset = Uint8Array.from([0, ...readCharset(old, dictInt(d.get(15)), n).flatMap(u16)]);
    const pv = d.get(18); let split = 0; { const v = pv[0]; split = v === 28 ? 3 : v === 29 ? 5 : v >= 247 ? 2 : 1; }
    const psize = dictInt(pv.slice(0, split)), poff = dictInt(pv.slice(split));
    const priv = writeDict([...readDict(old.slice(poff, poff + psize)).filter(([op]) => op !== 19 && op !== 20 && op !== 21), [20, cffInt(0)], [21, cffInt(0)]]);
    const chars = writeIndex(strings), keep = readDict(top.items[0]).filter(([op]) => ![5, 15, 16, 17, 18].includes(op));
    const make = (a, b, c) => writeIndex([writeDict([...keep, [5, bbox.flatMap(cffInt)], [15, cffLong(a)], [17, cffLong(b)], [18, [...cffLong(priv.length), ...cffLong(c)]]])]);
    const head = 4 + name.raw.length + make(0, 0, 0).length + str.raw.length + gsubr.length, a = head, b = a + charset.length, c = b + chars.length;
    return cat([Uint8Array.of(1, 0, 4, 4), name.raw, make(a, b, c), str.raw, gsubr, charset, chars, priv]);
  };

  /* ---- sfnt ---- */
  const readTables = b => {
    const v = view(b), T = {}; for (let i = 0, o = 12; i < v.getUint16(4); i++, o += 16) T[String.fromCharCode(...b.slice(o, o + 4))] = b.slice(v.getUint32(o + 8), v.getUint32(o + 8) + v.getUint32(o + 12));
    return T;
  };
  const checksum = b => { let s = 0; for (let i = 0; i < b.length; i += 4) s = s + ((b[i] << 24 | (b[i + 1] || 0) << 16 | (b[i + 2] || 0) << 8 | (b[i + 3] || 0)) >>> 0) >>> 0; return s; };
  const pad = b => b.length % 4 ? cat([b, new Uint8Array(4 - b.length % 4)]) : b;
  const writeTables = T => {
    const tags = Object.keys(T).sort(), n = tags.length, e = Math.floor(Math.log2(n)), r = 16 << e; let o = 12 + 16 * n; const dir = [], body = [];
    view(T.head).setUint32(8, 0);
    for (const t of tags) { dir.push(...[...t].map(c => c.charCodeAt(0)), ...u32(checksum(T[t])), ...u32(o), ...u32(T[t].length)); const p = pad(T[t]); body.push(p); o += p.length; }
    const out = cat([Uint8Array.from([...[79, 84, 84, 79], ...u16(n), ...u16(r), ...u16(e), ...u16(16 * n - r), ...dir]), ...body]);
    const h = view(out).getUint32(12 + 16 * tags.indexOf('head') + 8); view(out).setUint32(h + 8, 0xB1B0AFBA - checksum(out) >>> 0); return out;
  };

  const cache = new Map();
  /** The base font with every outline, width and derived metric replaced. Features and character map stay. */
  const buildOTF = (glyphs, order, base) => {
    const T = readTables(base), hm = [], strings = []; let box = null, wide = 0, minL = 32767, minR = 32767, ext = -32768, sum = 0, cnt = 0;
    for (const n of order) {
      const g = glyphs[n], cs = resolve(glyphs, n), key = JSON.stringify([g.w, cs]); let hit = cache.get(n);
      if (!hit || hit.key !== key) { const r = cs.map(c => c.map(p => [Math.round(p[0]), Math.round(p[1]), p[2]])), b = bounds(r); cache.set(n, hit = { key, s: charstring(r, g.w), b: b && b.map(Math.round) }); }
      const w = Math.max(0, Math.round(g.w)), b = hit.b; strings.push(hit.s); hm.push(...u16(w), ...u16(b ? b[0] : 0)); wide = Math.max(wide, w); if (w) { sum += w; cnt++; }
      if (b) { box = box ? [Math.min(box[0], b[0]), Math.min(box[1], b[1]), Math.max(box[2], b[2]), Math.max(box[3], b[3])] : b.slice(); minL = Math.min(minL, b[0]); minR = Math.min(minR, w - b[2]); ext = Math.max(ext, b[2]); }
    }
    T.hmtx = Uint8Array.from(hm); T['CFF '] = buildCFF(T['CFF '], strings, box);
    const hh = view(T.hhea), hd = view(T.head), os = view(T['OS/2']);
    hh.setUint16(10, wide); hh.setInt16(12, minL); hh.setInt16(14, minR); hh.setInt16(16, ext); hh.setUint16(34, order.length);
    box.forEach((v, i) => hd.setInt16(36 + 2 * i, v)); os.setInt16(2, Math.round(sum / cnt)); os.setUint16(74, Math.max(os.getUint16(74), box[3])); os.setUint16(76, Math.max(os.getUint16(76), -box[1]));
    return writeTables(T);
  };

  const deflate = async b => new Uint8Array(await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream('deflate'))).arrayBuffer());
  const toWOFF = async otf => {
    const v = view(otf), n = v.getUint16(4), dir = [], body = []; let o = 44 + 20 * n;
    for (let i = 0; i < n; i++) {
      const e = 12 + 16 * i, off = v.getUint32(e + 8), len = v.getUint32(e + 12), raw = otf.slice(off, off + len), z = await deflate(raw), d = z.length < len ? z : raw, p = pad(d);
      dir.push(...otf.slice(e, e + 4), ...u32(o), ...u32(d.length), ...u32(len), ...otf.slice(e + 4, e + 8)); body.push(p); o += p.length;
    }
    return cat([Uint8Array.from([0x77, 0x4F, 0x46, 0x46, ...otf.slice(0, 4), ...u32(o), ...u16(n), 0, 0, ...u32(otf.length), ...u16(1), ...u16(0), ...new Array(20).fill(0), ...dir]), ...body]);
  };

  /* ---- UFO ---- */
  const TYPE = [null, 'curve', 'curve', 'line', 'line'];
  const n3 = v => String(+(+v).toFixed(3));
  const glif = (name, g) => {
    const hex = u => u.toString(16).toUpperCase().padStart(4, '0'), L = [`<?xml version='1.0' encoding='UTF-8'?>`, `<glyph name="${name}" format="2">`, `  <advance${g.w ? ` width="${n3(g.w)}"` : ''}/>`.replace('  <advance/>', '')];
    for (const u of g.u || []) L.push(`  <unicode hex="${hex(u)}"/>`);
    L.push('  <outline>');
    for (const c of g.c) { L.push('    <contour>'); for (const [x, y, t] of c) L.push(`      <point x="${n3(x)}" y="${n3(y)}"${t ? ` type="${TYPE[t]}"` : ''}${t % 2 ? ' smooth="yes"' : ''}/>`); L.push('    </contour>'); }
    for (const [b, ...m] of g.k || []) L.push(`    <component base="${b}"` + ['xScale', 'xyScale', 'yxScale', 'yScale', 'xOffset', 'yOffset'].map((k, i) => m[i] === [1, 0, 0, 1, 0, 0][i] ? '' : ` ${k}="${n3(m[i])}"`).join('') + '/>');
    L.push('  </outline>');
    if (g.m) L.push('  <lib>', '    <dict>', '      <key>public.markColor</key>', `      <string>${g.m}</string>`, '    </dict>', '  </lib>');
    return L.filter(Boolean).join('\n') + '\n</glyph>\n';
  };

  const CRC = Uint32Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n; });
  const crc32 = b => { let c = ~0; for (const v of b) c = CRC[(c ^ v) & 255] ^ c >>> 8; return ~c >>> 0; };
  /** Stored (uncompressed) zip from { path: string | bytes }. */
  const zip = files => {
    const le16 = v => [v & 255, v >> 8 & 255], le32 = v => [v & 255, v >>> 8 & 255, v >>> 16 & 255, v >>> 24], enc = new TextEncoder(), body = [], dir = []; let o = 0, n = 0;
    for (const [p, d] of Object.entries(files)) {
      const name = enc.encode(p), data = typeof d === 'string' ? enc.encode(d) : d, c = [...le16(20), ...le16(0x800), 0, 0, ...le16(0), ...le16(0x5C21), ...le32(crc32(data)), ...le32(data.length), ...le32(data.length), ...le16(name.length), 0, 0];
      body.push(Uint8Array.from([0x50, 0x4B, 3, 4, ...c]), name, data); dir.push(Uint8Array.from([0x50, 0x4B, 1, 2, 20, 0, ...c, ...new Array(10).fill(0), ...le32(o)]), name); o += 30 + name.length + data.length; n++;
    }
    const d = cat(dir); return cat([...body, d, Uint8Array.from([0x50, 0x4B, 5, 6, 0, 0, 0, 0, ...le16(n), ...le16(n), ...le32(d.length), ...le32(o), 0, 0])]);
  };
  const ufoZip = (glyphs, font) => {
    const root = `Frobe-${font.cut}.ufo/`, out = {}; for (const [p, t] of Object.entries(font.ufo)) out[root + p] = t;
    for (const n of font.order) out[root + 'glyphs/' + glyphs[n].f] = glif(n, glyphs[n]);
    return zip(out);
  };

  /* what a glyph that is not Froben's is: a letter with a mark, another letter, a sign, or one of the small capitals; '' for his own */
  const kind = (n, F, E) => { const g = F.glyphs[n], u = g.u[0] ?? F.glyphs[n.replace(/\.alt$/, '')]?.u[0], letter = u && /[\p{Lu}\p{Ll}]/u.test(String.fromCodePoint(u)); return !E[n] || E[n].s ? '' : /\.sc(\.alt)?$/.test(n) ? 'small' : !letter ? 'signs' : g.k.some(k => /comb/.test(k[0])) || /caron$/.test(n) ? 'accented' : 'letters'; };
  return { kind, on, isLine, resolve, transform, segments, reverse, path, at, bounds, buildOTF, toWOFF, glif, ufoZip, zip, fromBase64 };
})();
if (typeof module !== 'undefined') module.exports = Frobe;
