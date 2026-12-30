# Changing letters by hand

How to change a letter in Frobe, put the change in the repository and on the site, and why it stays there when the font is drawn again.

![The R of Punch in the editor, with one corner selected and its x set to 178](docs/editing.png)

## In short

```sh
source .venv/bin/activate
node web/serve.mjs                  # open http://localhost:1516/web/editor.html
```

Change the letter, click **Save to sources**, then:

```sh
git add sources fonts web/data
git commit -m "Punch: straighten the stem of the R"
git push
```

About a minute after the push the site has the new letter.

## Set up once

You need Node, Python 3 and git.

```sh
git clone https://github.com/y-a-v-a/frobe.git && cd frobe
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-fonts.txt
```

The `.venv` folder keeps the Python packages out of the rest of your system. Activate it in every new terminal, before you start the server: the server uses it to rebuild the fonts.

## Change a letter

1. Pick the cut at the top right, **OG** or **Punch**. Each has its own letters and its own edits.
2. Pick the letter on the left, or type its name in the search field.
3. Move points. A square is a corner, a circle a smooth point. The keys are listed at the bottom of the right column.
4. Watch the line of text below, which uses the edited font.
5. Click **Save to sources**. This writes the letter into `sources/`, and rebuilds the fonts and the data of the site for that cut.

A red dot marks a letter with edits that are not saved yet. **Revert letter** takes it back to the last save.

### Example: one straight line in the R

The right side of the stem of the R in Punch has two corners, above and below the bar. They are at x = 177 and x = 170, while the edge starts and ends at 178.

1. Click the upper corner, type `178` in the field **x** and press Enter.
2. Do the same with the lower corner. The field works for one point at a time.
3. Save. The edge is one vertical line now, and the R in Ŕ, Ř and Ŗ has changed with it.

### What changes along, and what does not

- **Letters built from parts follow the shape.** Change the R and you change Ŕ, Ř and Ŗ. The J is an I and the U is a V, so they follow too. The other J and U, those of the switch `ss07`, are drawings of their own: `J.alt` and `U.alt`. The evidence page says for each letter what it is made from.
- **They do not follow the width.** After changing the width of the R, give Ŕ, Ř and Ŗ the same width.
- **Small versions are drawings of their own**: the small capital R, and the R inside ®.
- **The other cut never changes.** Both cuts have the same widths, so that a text keeps its line breaks. If you change a width in one cut, change it in the other as well. A test checks this.

## Edits from the online editor

The editor on the site cannot write to the repository. Its edits stay in your browser, and the local editor does not see them. To bring them over:

1. Online: *Export → Edits only (JSON)*.
2. Local: *Export → Import edits…*, then **Save to sources**.

## With another font editor

The files in `sources/` are ordinary UFOs, which most font editors can open. After saving there, rebuild:

```sh
python3 tools/draw/build.py Punch && python3 tools/site/web_font.py Punch
```

Then run `python3 tools/draw/hand.py`. If it lists many letters that you did not touch, the program rewrote their outlines when it saved. Put those back before you commit, see [Undo](#undo).

## Drawing the font again

`tools/redraw.sh` draws all letters again from the measurements, `tools/run.sh` starts all the way back at the scans. You need neither to change a letter. If somebody does run them, **your letters are kept**.

How that works: `research/drawn_og.json` and `research/drawn_punch.json` hold a fingerprint of each letter as the scripts last drew it. A letter in `sources/` with another fingerprint was changed by hand, and the scripts leave it alone. You do not have to mark anything. Letters you added or removed and kerning are kept as well. The scripts work in a draft folder first, so a redraw that breaks off halfway does no harm.

```sh
python3 tools/draw/hand.py                  # which letters were changed by hand?
python3 tools/draw/hand.py drop Punch R     # give up this change: the next redraw draws the R again
```

Good to know:

- If the drawing method gets better, a letter you changed does not profit. The redraw tells you so, and keeps yours.
- Do not edit or delete the two `drawn_*.json` files. Without them your changes cannot be told apart, and the redraw stops before it writes anything.
- On the evidence page, a letter you changed says "changed by hand" where the measured error was. That number was about the old outline.

## Undo

| When | How |
|---|---|
| Not saved yet | **Undo** (⌘Z), or **Revert letter** |
| Saved, not committed | `git restore sources fonts web/data` drops everything since the last commit |
| Committed | `git revert <commit>`, then `git push` |
| One letter of an older version | `git restore --source=<commit> sources/Frobe-Punch.ufo/glyphs/R_.glif`, then rebuild as [above](#with-another-font-editor) |

File names of capitals have an underscore, so that `R_.glif` and `r.glif` can live on a disk that ignores case. Reload the editor after an undo with git.

## When something goes wrong

- **"Fonts were not rebuilt: … No module named 'ufoLib2'"**: your letter is saved, but the server runs without the Python packages. Stop it with Ctrl C, activate `.venv`, start it again and rebuild as [above](#with-another-font-editor).
- **"address already in use"**: the server is still running in another terminal. Or use another port: `node web/serve.mjs 1517`.
- **There is no button "Save to sources"**: you are looking at the site, or opened the file directly. Use the address `localhost`.
- **The site still shows the old letter**: wait a minute and reload without the cache (⇧⌘R).
- **Your programs still show the old font**: remove it in Font Book and install the new file from `fonts/`.

## Before a release

The version is in one place, `VERSION` in `tools/draw/build.py`. Raise it, rebuild both cuts, and run the tests:

```sh
python3 tools/draw/build.py && python3 tools/site/web_font.py
python3 tools/test/hand_test.py
node --test web/test/core.test.cjs
```
