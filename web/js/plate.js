/* Folio 192: the ink of the scan in red, the same words typed in Frobe over it in blue. */
function plate(el, { from = 0, to = FROBE_JOHN.h, off = [0, 0], drag = true } = {}) {
  const J = FROBE_JOHN, esc = s => s.replace(/&/g, '&amp;');
  el.classList.add('plate'); el.style.aspectRatio = `${J.w} / ${to - from}`; el.style.containerType = 'inline-size';
  el.innerHTML = `<img src="img/john-ink.webp" alt="The Latin column of folio 192, beginning In principio erat uerbum, as printed in 1516" style="top:${-from / J.w * 100}cqw;inset-block-end:auto" draggable="false">` +
    `<svg class="font" viewBox="0 ${from} ${J.w} ${to - from}" role="img" aria-label="The same text set in Frobe"><g font-size="${J.size}">${J.lines.flat().map(([t, x, y]) => `<text x="${x}" y="${y}">${esc(t)}</text>`).join('')}</g></svg>`;
  const g = el.querySelector('g'), img = el.querySelector('img'), svg = el.querySelector('svg'); let pos = off, id = 0;
  const show = (x, y) => { pos = [x, y]; g.setAttribute('transform', `translate(${x} ${y})`); };
  const glide = (to, ms = 700) => {
    const a = pos, t0 = performance.now(), my = ++id; if (matchMedia('(prefers-reduced-motion: reduce)').matches) return show(...to);
    const step = t => { const k = Math.min(1, (t - t0) / ms), e = 1 - (1 - k) ** 4; if (my !== id) return; show(a[0] + (to[0] - a[0]) * e, a[1] + (to[1] - a[1]) * e); if (k < 1) requestAnimationFrame(step); };
    requestAnimationFrame(step);
  };
  show(...off);
  if (drag) {
    el.style.touchAction = 'pan-y'; el.style.cursor = 'grab'; let s = null;
    el.addEventListener('pointerdown', e => { id++; s = [e.clientX, e.clientY, ...pos]; el.setPointerCapture(e.pointerId); el.style.cursor = 'grabbing'; });
    el.addEventListener('pointermove', e => { if (s) { const k = J.w / el.clientWidth; show(s[2] + (e.clientX - s[0]) * k, s[3] + (e.clientY - s[1]) * k); } });
    const end = () => { if (s) { s = null; el.style.cursor = 'grab'; glide([0, 0]); } }; el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  }
  return { show, glide, img, svg };
}
