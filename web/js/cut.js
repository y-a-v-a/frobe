/* The two cuts. OG is the edge of the average print of 1516, Punch an estimate of the metal behind it. This runs in the head of every page, before anything is drawn.
 * The choice is kept in this browser; ?cut=Punch in a link wins. Anything with data-cut-to="OG" or "Punch" switches, and pages that draw outlines themselves listen for the event "cut". */
const Cut = (() => {
  const ALL = ['OG', 'Punch'], KEY = 'frobe.cut', root = document.documentElement, find = c => ALL.find(n => n.toLowerCase() === String(c).toLowerCase());
  const kept = () => { try { return localStorage.getItem(KEY); } catch { return /^frobe\.cut=/.test(window.name) ? window.name.slice(KEY.length + 1) : ''; } };   // no storage in a sandbox, but a frame keeps its name from page to page
  let now = find(new URLSearchParams(location.search).get('cut')) || find(kept()) || 'OG';
  const mark = () => { root.dataset.cut = now; for (const b of document.querySelectorAll('[data-cut-to]')) b.setAttribute('aria-pressed', b.dataset.cutTo === now); };
  const choose = c => { c = find(c); if (!c || c === now) return; now = c; try { localStorage.setItem(KEY, c); } catch { window.name = `${KEY}=${c}`; } mark(); dispatchEvent(new CustomEvent('cut', { detail: c })); };
  mark(); addEventListener('DOMContentLoaded', mark); addEventListener('click', e => { const b = e.target.closest?.('[data-cut-to]'); if (b) choose(b.dataset.cutTo); });
  return { ALL, choose, get now() { return now; }, get other() { return ALL[1 - ALL.indexOf(now)]; }, get font() { return FROBE_FONTS[now]; }, get face() { return `"Frobe ${now}"`; }, on: f => addEventListener('cut', () => f(now)) };
})();
