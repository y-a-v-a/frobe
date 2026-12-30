/* The two sheets on use.html, each 1000 by 1414 units, the shape of A4 or A2. Real type, not pictures: they follow the fonts.
 * The small words around "Quot homines" are packed by tools/site/crowd.py, pictures of both sheets come from tools/site/sheets.cjs. */
{ const $ = s => document.querySelector(s);
/* t(text, x, y, size, colour, turn, more) sets a line of type */
const t = (s, x, y, size, c = 'k', turn = 0, more = '') => `<text class="${c}" font-size="${size}" ${turn ? `transform="translate(${x} ${y}) rotate(${turn})"` : `x="${x}" y="${y}"`} ${more}>${s}</text>`, sheet = (id, cls, say, body) => { $(id).innerHTML = `<svg viewBox="0 0 1000 1414" class="${cls}" role="img" aria-label="${say}">${body}</svg>`; };
const gloss1 = (s, x, y, turn = 0, c = 'k', more = '') => t(s, x, y, 25, c + ' new', turn, more), gloss = (x, y, en, nl, c = 'k', more = '') => gloss1(en, x, y, 0, c, more) + gloss1(nl, x, y + 28, 0, c, more);

/* OG: air, haste and water */
const WATER = 1196, wave = [...Array(80)].map((_, i) => [i * 2, i === 79 ? 60 : 2, Math.round((2 + i * .17) * Math.sin(i * .31) * 10) / 10]);
sheet('#sheet-og', 'og old', 'Four adages in Frobe OG on red: Homo bulla in rising bubbles, Sursum ac deorsum running up and down, Festina lente fast and slow, In aqua scribis above its reflection in blue water',
  `<defs><g id="aq">${t('In aqua scribis', 66, WATER, 181, '')}</g>${wave.map(([y, h], i) => `<clipPath id="w${i}"><path d="M-40 ${WATER + y}h1080v${h + .7}H-40z"/></clipPath>`).join('')}</defs>
  <path class="r" d="M0 0h1000v1414H0z"/>
  ${[[366, 672, 950, 'w'], [338, 742, 270, 'b'], [664, 806, 190, 'w'], [806, 850, 110, 'b'], [742, 946, 70, 'w'], [786, 992, 50, 'b'], [746, 1022, 34, 'w'], [776, 1046, 22, 'b']].map(b => t('O', ...b)).join('')}
  ${t('Homo bulla', 736, 366, 98, 'k', 0, 'text-anchor="middle"')}${gloss(736, 412, 'Man is a bubble', 'De mens is een bel', 'k', 'text-anchor="middle"')}
  ${t('Surſum', 166, 640, 204, 'k', -90)}${t('ac deorſum', 214, 78, 146, 'w', 90)}${gloss1('up and down', 199, 640, -90)}${gloss1('op en neer', 183, 78, 90)}
  ${t('Festina', 46, 968, 392, 'k', -7, 'letter-spacing="-9"')}${gloss1('Hurry slowly. Haast je langzaam.', 346, 966, -7)}
  ${[['l', 70], ['e', 206], ['n', 372], ['t', 590], ['e', 886]].map(([c, x]) => t(c, x, 1044, 112, 'w')).join('')}
  <path class="b" d="M0 ${WATER}h1000v218H0z"/><use href="#aq" class="k"/>
  ${wave.map(([, , dx], i) => `<g clip-path="url(#w${i})"><use href="#aq" class="w" transform="translate(${dx} ${2 * WATER}) scale(1 -1)"/></g>`).join('')}
  ${gloss1('You write on water. Je schrijft op water.', 66, 1380)}`);

/* Punch: a crowd, a stagger, a mirror and almost nothing */
const REEL = [[36, 1098, 0], [90, 1098, -3], [160, 1098, 0], [178, 1102, 5], [247, 1100, -6], [284, 1106, 8], [362, 1104, -9], [430, 1098, 0], [452, 1104, -7], [528, 1098, 10], [604, 1106, -12], [664, 1100, 14], [732, 1112, -17], [792, 1078, 34], [892, 1092, 82]], col = k => REEL.map(r => r[k]).join(' ');   // place, height and tilt of each letter
sheet('#sheet-punch', 'pu', 'Four adages in Frobe Punch on white: Quot homines, tot sententiae in a crowd of small words for yes, no and maybe, Ne quid nimis very small, In vino veritas staggering, Nosce teipsum in front of a mirror',
  `<path class="w" d="M0 0h1000v1414H0z"/>${FROBE_CROWD.map(([s, x, y, size, turn, c]) => t(s, x, y, size, c, turn)).join('')}
  ${t('Quot', 36, 268, 336)}${t('homines', 188, 478, 262, 'r')}${t('tot', 796, 40, 300, 'b', 90)}${t('sententiæ', 44, 738, 284)}
  ${gloss1('So many heads, so many minds. Zoveel hoofden, zoveel zinnen.', 44, 842)}
  ${t('Ne quid nimis', 500, 906, 17, 'k', 0, 'text-anchor="middle"')}${t('Nothing too much. Niets te veel.', 500, 925, 17, 'k', 0, 'text-anchor="middle"')}
  <text class="k" font-size="160" x="${col(0)}" y="${col(1)}" rotate="${col(2)}">In <tspan class="r">vino</tspan> veritas</text>${gloss1('In wine, truth. In wijn, waarheid.', 44, 1152)}
  <defs><g id="self">${t('Nosce', 32, 1262, 104, '')}${t('teipsum', 24, 1362, 172, '')}${gloss1('Know yourself', 272, 1226, 0, '')}${gloss1('Ken jezelf', 272, 1256, 0, '')}</g></defs>
  <use href="#self" class="k"/><path class="b" d="M500 1180h500v234H500z"/><use href="#self" class="w" transform="matrix(-1 0 0 1 1000 0)"/>`); }
