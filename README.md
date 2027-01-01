# Frobe

One roman in two cuts, measured from one book: Erasmus's *Novum Instrumentum omne*, printed by Johann Froben in Basel in 1516.

- **Frobe OG** is the print: the average of up to 360 prints of each letter, ink spread and all.
- **Frobe Punch** is the metal behind it, as far as the prints give it away: corners are sharp, stems straight, and some of the ink has gone off. For new work.

Both have the same characters and the same widths, so a text keeps its line breaks when you switch.

![The word Regina, left in OG and right in Punch](docs/social-preview-cuts.png)

![Folio 192 as printed, in red, and the same words set in Frobe, in blue](web/img/overlay.png)

Red is the ink of 1516, blue is OG, black is where they agree. The text of this page was not used to make the font.

Nothing was corrected for readability, in either cut. The widths are the widths of Froben's metal, solved from nearly 500,000 pairs of neighboring letters. What he did not have (J, U, W, v, j, accented letters, signs such as @ and €) is assembled from pieces of what he had. The accents are those of his Greek.

<p><img src="docs/sheet-og.png" width="49%" alt="A sheet in Frobe OG on red: four adages of Erasmus in many sizes and directions"> <img src="docs/sheet-punch.png" width="49%" alt="A sheet in Frobe Punch on white: four more adages, one of them in a crowd of small words"></p>

Eight adages of Erasmus, set to do what they say. Left OG, right Punch.

## Use

The fonts are in `fonts/`: OTF for the desktop, WOFF2 for the web, TTF for programs that insist.

```css
@font-face { font-family: "Frobe OG"; src: url(Frobe-OG.woff2) format("woff2"); }
@font-face { font-family: "Frobe Punch"; src: url(Frobe-Punch.woff2) format("woff2"); }
.page { font: 24px/1 "Frobe Punch"; font-feature-settings: "ss01"; }
```

In a font menu the family is Frobe, with the styles OG and Punch. Some programs show *Frobe OG* and *Frobe Punch* instead. Until version 1.1, OG was called Frobe Regular.

`line-height: 1` is Froben's own setting. Everything historical is a switch, except the ligatures:

| Feature | What it does |
|---|---|
| `liga` (on) | ct, ſt, ſſ, ff, fl |
| `ss01`, `hist` | spelling of 1516: long s, u for v, i for j, final ij |
| `ss02` | contractions: que, quam, qui, quod, per, pro, -rum, -us, -tur, tildes for m and n |
| `ss03` | the other -rum |
| `ss04`, `ss06` | steep hyphen, long sloped hyphen |
| `ss05` | second castings of H and que, the clean colon, and the 9 that is a turned 6 |
| `ss07` | a J and a U of their own, after Basel 1569. Without it, J is the I and U is the V, as in 1516 |
| `smcp`, `c2sc` | capitals of the heading fount |
| `dlig` | ae and oe as æ and œ |
| `salt` | all alternates of a letter |

Each cut has 594 glyphs: enough for every language of the European Union that is written in Latin letters, and for Icelandic, Norwegian, Turkish and Welsh. Vietnamese, Greek and Cyrillic are not in it. In the UFOs, green marks what was measured and orange what was assembled.

## Pages

Open `web/index.html` in a browser. No server needed. The switch at the top of each page sets it in the other cut.

- **Specimen**: type your own text, the title page reset line for line, all characters.
- **In use**: the opening of the New Testament set as a book of today, in English and Dutch, next to the same page of 1516. The first articles of the Universal Declaration of Human Rights, set flush left. And two sheets of play with adages of Erasmus.
- **Making of**: how it was measured and what turned up along the way.
- **Evidence**: every letter next to ten random prints of it, with its numbers.
- **Editor**: change points, curves and spacing on top of the averaged print, with a live preview. Each cut has its own edits.

## Host

The repository is the website: no build step, only relative paths. On GitHub Pages:

1. *Settings → Pages → Build and deployment → Source*: **Deploy from a branch**.
2. Pick the branch and the folder **/ (root)**, then *Save*.

After a minute or so the site is at `https://y-a-v-a.github.io/frobe/`, and every push to that branch updates it. On a free plan the repository has to be public. The site is public in any case.

Any other static host works the same way: upload `index.html`, `web/`, `fonts/`, `docs/`, `LICENSE` and `OFL.txt`. In the hosted editor, edits stay in the visitor's browser; *Save to sources* only appears on the local server.

## Edit

`web/editor.html` also works straight from disk. Edits stay in that browser until you export them as OTF, WOFF, UFO or JSON.

To write changes back into the sources, start the local server first:

```sh
pip install -r requirements-fonts.txt
node web/serve.mjs                  # http://localhost:1516/web/editor.html
```

*Save to sources* then writes the glyphs into the UFO and rebuilds the fonts. Letters changed by hand are kept when `tools/redraw.sh` or `tools/run.sh` draws the font again.

**[EDITING.md](EDITING.md) is the full guide**: setting up, a worked example, putting changes on the site, other font editors, undo, and what to do when something goes wrong.

## What is where

| Folder | |
|---|---|
| `fonts/` | the fonts, ready to use |
| `sources/` | one UFO per cut, and the OpenType features they share |
| `web/` | the site and the editor |
| `docs/` | pictures and a video for sharing |
| `research/` | everything that was measured |
| `tools/measure/` | from the scans to average letters and numbers |
| `tools/draw/` | from there to the fonts; `punch.py` is what sets Punch apart |
| `tools/site/` | data and pictures for the site |

## Rebuild from the scans

`tools/run.sh` does everything: it downloads the scans, finds and names some 700,000 letters, averages them and draws both cuts. It is slow and needs a case-sensitive file system, which a standard macOS volume is not. You do not need it to change the font.

## Tests

```sh
python3 tools/test/hand_test.py
node --test web/test/core.test.cjs
NODE_PATH=$(npm root -g) node --test web/test/use.test.cjs         # needs Playwright
NODE_PATH=$(npm root -g) node --test web/test/split.test.cjs       # needs Playwright
NODE_PATH=$(npm root -g) node --test web/test/editor.test.cjs      # needs Playwright
```

## More

[EDITING.md](EDITING.md) explains how to change letters. [PROGRESS.md](PROGRESS.md) has the method, the findings and every trade-off.

Scans: Smithsonian Libraries, through the [Internet Archive](https://archive.org/details/nouuminstrument00eras). A second copy, from the national library in Rome, served as a check and added prints of K, k and Y. Three later books on the Making-of page: More’s *Utopia*, 1518 ([John Carter Brown Library](https://archive.org/details/deoptimoreipstat00more)), and Ramus, 1569 ([national library in Rome](https://archive.org/details/bub_gb_WQcXez4KdFsC)) and 1585 ([University Library Basel](https://doi.org/10.3931/e-rara-3728)).

## License

- **The fonts** are under the [SIL Open Font License 1.1](OFL.txt): `fonts/`, `sources/`, and the copies inside `web/data/font-og.js` and `font-punch.js`. No font name is reserved.
- **Everything else** is under the [MIT License](LICENSE): the site and editor in `web/`, the scripts in `tools/`, the measurements in `research/` and the documentation.
- **The Bible texts** in `web/use.html` are not ours. English: *Berean Standard Bible*, public domain. Dutch: *Gods Boek*, copyright © Operation Mobilization International, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Both through [eBible.org](https://ebible.org), with no word changed.
- **The scans** are in the public domain, according to the two libraries that hold the *Novum Instrumentum*; the later books date from the 16th century as well. The crops of them in `web/img/` stay that way.

---

Opus 5.6 and Vincent Bruijn, December 2026
