# Frobe

One roman, regular weight, measured from one book: Erasmus's *Novum Instrumentum omne*, printed by Johann Froben in Basel in 1516.

![Folio 192 as printed, in red, and the same words set in Frobe, in blue](web/img/overlay.png)

Red is the ink of 1516, blue is the font, black is where they agree. The text of this page was not used to make the font.

Nothing was corrected for readability. The outlines are the median of up to 360 prints of each letter, ink spread included. The widths are the widths of Froben's metal, solved from nearly 500,000 pairs of neighboring letters. What he did not have (J, U, W, v, j, accented letters, signs such as @ and €) is assembled from pieces of what he had. The accents are those of his Greek.

## Use

The fonts are in `fonts/`: OTF for the desktop, WOFF2 for the web, TTF for programs that insist.

```css
@font-face { font-family: Frobe; src: url(Frobe-Regular.woff2) format("woff2"); }
.page { font: 24px/1 Frobe; font-feature-settings: "ss01"; }
```

`line-height: 1` is Froben's own setting. Everything historical is a switch, except the ligatures:

| Feature | What it does |
|---|---|
| `liga` (on) | ct, ſt, ſſ, ff, fl |
| `ss01`, `hist` | spelling of 1516: long s, u for v, i for j, final ij |
| `ss02` | contractions: que, quam, qui, quod, per, pro, -rum, -us, -tur, tildes for m and n |
| `ss03` | the other -rum |
| `ss04`, `ss06` | steep hyphen, long sloped hyphen |
| `ss05` | second castings of H and que, the clean colon, and the 9 that is a turned 6 |
| `smcp`, `c2sc` | capitals of the heading fount |
| `dlig` | ae and oe as æ and œ |
| `salt` | all alternates of a letter |

The font has 567 glyphs: enough for every language of the European Union that is written in Latin letters, and for Icelandic, Norwegian, Turkish and Welsh. Vietnamese, Greek and Cyrillic are not in it. In the UFO, green marks what was measured and orange what was assembled.

## Pages

Open `web/index.html` in a browser. No server needed.

- **Specimen**: type your own text, the title page reset line for line, all characters.
- **Making of**: how it was measured and what turned up along the way.
- **Evidence**: every letter next to ten random prints of it, with its numbers.
- **Editor**: change points, curves and spacing on top of the averaged print, with a live preview.

## Host

The repository is the website: no build step, only relative paths. On GitHub Pages:

1. *Settings → Pages → Build and deployment → Source*: **Deploy from a branch**.
2. Pick the branch and the folder **/ (root)**, then *Save*.

After a minute or so the site is at `https://y-a-v-a.github.io/frobe/`, and every push to that branch updates it. On a free plan the repository has to be public. The site is public in any case.

Any other static host works the same way: upload `index.html`, `web/`, `fonts/`, `LICENSE` and `OFL.txt`. In the hosted editor, edits stay in the visitor's browser; *Save to sources* only appears on the local server.

## Edit

`web/editor.html` also works straight from disk. Edits stay in that browser until you export them as OTF, WOFF, UFO or JSON.

To write changes back into the sources, start the local server first:

```sh
pip install -r requirements.txt     # first block is enough
node web/serve.mjs                  # http://localhost:1516/web/editor.html
```

*Export → Save to sources* then writes the glyphs into `sources/Frobe-Regular.ufo` and rebuilds the fonts. The UFO opens in Glyphs, RoboFont, FontForge or any other font editor too. After editing it there, run `python3 tools/build.py && python3 tools/web_font.py`.

**Careful:** `tools/redraw.sh` and `tools/run.sh` draw all letters again from the measurements and overwrite manual edits.

## Rebuild from the scans

`tools/run.sh` does everything: it downloads the scans, finds and names some 700,000 letters, averages them and draws the font. It is slow and needs a case-sensitive file system, which a standard macOS volume is not. You do not need it to change the font.

## Tests

```sh
node --test web/test/core.test.cjs
NODE_PATH=$(npm root -g) node --test web/test/editor.test.cjs      # needs Playwright
```

## More

[PROGRESS.md](PROGRESS.md) has the method, the findings and every trade-off.

Scans: Smithsonian Libraries, through the [Internet Archive](https://archive.org/details/nouuminstrument00eras). A second copy, from the national library in Rome, served as a check and added prints of K, k and Y.

## License

- **The font** is under the [SIL Open Font License 1.1](OFL.txt): `fonts/`, `sources/`, and the copy of the font inside `web/data/font.js`. No font name is reserved.
- **Everything else** is under the [MIT License](LICENSE): the site and editor in `web/`, the scripts in `tools/`, the measurements in `research/` and the documentation.
- **The scans** are in the public domain, according to both libraries. The crops of them in `web/img/` stay that way.

---

Opus 5.6 and Vincent Bruijn, December 2026
