# Progress log

A typeface drawn from one book: Desiderius Erasmus (ed.), *Novum Instrumentum omne*, Johann Froben, Basel, February/March 1516.

Newest entries are at the bottom. Decisions that cost something are marked **Trade-off**.

## 1. Finding the source

- The linked image (`Erasmus_hieronymus.jpg`, Wikimedia Commons) is **not a page of the *Novum Instrumentum***. It is the opening of Erasmus's *Eximii doctoris Hieronymi Stridonensis vita*, from Froben's edition of Jerome, also 1516. Same press, same year.
- The *Novum Instrumentum* itself is on archive.org in two independent copies:
  - **SI**: Smithsonian Libraries, `nouuminstrument00eras`, 592 images, about 3000 x 4500 px, color, very even lighting. Main source.
  - **ROMA**: Biblioteca Nazionale Centrale di Roma (Google), `bub_gb_wd8jyWdVYRYC`, 1040 images, about 2500 x 3700 px. It includes the *Annotationes*, which SI lacks. Used as a cross-check and for rare characters.
- Side by side, the main Latin roman of the *Novum Instrumentum* and the type of the linked Jerome page are the same face (same H with dropped crossbar flourish, Q, &, ij, que-sorts, ct/st/long-s ligatures). So the font can be based on the book that was named and still match the image that was linked.
- e-rara.ch (Basel copy) sits behind a browser check for automated clients. I left it alone.

## 2. What the book contains

Surveyed 80+ pages of SI and 22 of ROMA.

- **One text roman** sets the whole Latin side: dedication to Leo X, *Paraclesis*, *Methodus*, *Apologia*, the Latin column and the arguments. That is the face to draw. It is set solid: the line pitch is constant at 83-84 px in SI and x-height is about half of it.
- **Capitals of a second, smaller fount** set the headings and running heads (letterspaced). Next to text capitals they are about 3/4 the height, so they are not just the text caps letterspaced.
- **A smaller roman** (line pitch about 0.82 of the text) sets the *Annotationes* and errata, found only in ROMA. Different punches, so it is not mixed into the main letters.
- **Greek** by the same press sets the facing column. It is a separate fount with its own logic (ligatures, abbreviations) and is not part of the roman.

### Sorts seen in the text roman

(Corrected later; the first survey listed fi and ffi as ligatures. They are not, see section 5.)

- a to z without j, v, w. k occurs only as a signature letter at the foot of four pages.
- Capitals without J, U, W. V serves for U, I for J. K, X, Y, Z occur as signatures; X also in the chapter numbers in the margin.
- æ œ &
- Ligatures: ct, ſt, ſſ, ff, fl, and ij for a final -ii.
- Vowels and m n p q with the tilde cast on: ã ẽ ĩ õ ũ m̃ ñ p̃ q̃.
- Scribal sorts: que, quam, qui ꝗ, quod ꝙ, per ꝑ, pro ꝓ, ver ꝟ, two forms of -rum (ꝝ and a small capital ꝶ), -us ꝰ, -tur, d and l with a hook, đ, Q with *et* attached.
- Punctuation: period (a lozenge), comma, question mark, parentheses, and several hyphens, sloped and steep, which stand only at line ends. **There is no colon and no semicolon in the Latin of this book.**
- Old-style numerals, only in the folio numbers, much smaller than one would expect: the 1 is shorter than the x-height.

## 3. Network and sources: what was and was not used

- The default sandbox could not reach the image hosts. A dedicated environment with archive.org's IIIF server and Wikimedia allowed solved that.
- 232 full pages of SI at full resolution, plus the running-head strips of 554 pages, went into the measurements.
- **Trade-off:** ROMA is used for reading and cross-checking only, not for shapes. It has fewer pixels per letter and stronger JPEG compression; mixing it in would have blurred the averages. The price is that all shapes come from one physical copy.
- Scans and intermediate files are not in the repository (several GB). `tools/run.sh` rebuilds everything from the scans.

## 4. Method: average the metal, do not trace one letter

Tracing one good-looking letter gives you paper fiber, one inking and one damaged sort. So the font is built from *all* letters.

1. Pages are flattened and deskewed, lines found, ink split into connected blobs.
2. Blobs are matched against templates that I labelled by eye from clustered contact sheets. Result: **328,343 sorts identified**, from 32,356 i's down to 4 k's.
3. Every instance is registered to the running average of its class with sub-pixel accuracy (Lucas-Kanade, 5 rounds). Median correlation with the class average: 0.974.
4. The best half of each class, at most 360 impressions, is stacked at six times scan resolution. The **median** of the stack is what most impressions agree on. Dirt, broken serifs and fiber vanish; the wear and ink spread they all share stay.
5. The 50 % ink edge of that median becomes the outline. A dynamic program places the fewest cubic segments that stay within 1.6/1000 em of the edge.

Decisions:

- **The printed letter, not the punch.** The outlines include ink spread and the rounding of press on damp paper. **Trade-off:** set large, the letters look soft and dark, with no sharp serif anywhere. Subtracting a guessed ink gain would give a crisper font, but that would be my opinion about Froben's punches. The page is the evidence.
- **Nothing harmonized.** Stems of n and m differ slightly, serifs differ per letter, curves are not symmetrical. All kept. **Trade-off:** no hinting-friendly alignment; small sizes on low-resolution screens look uneven, as in 1516.
- **Median instead of mean.** The mean smears outliers into gray halos. The median loses real minority features, which is why the check in section 6 was needed.
- **Even inking for rare letters.** Letters found only in margins and signature lines are printed more heavily there. For letters with under 60 impressions I measured how much heavier their neighbors are than their own averages and took that amount off. This matters for K (3.5 units per side), m̃ (2.6) and above all X (8.7, measured against the I and V of the same chapter numbers). **Trade-off:** a correction, but one that comes from measurement, and it is listed per letter in `research/impression.json`.

## 5. Spacing: recovering the metal

Letters in a word stood body against body. So the distance between two neighbors is always (right part of the first) + (left part of the second), and the cast widths can be solved from the page.

- 206,000 pairs of neighbors, 572 kinds of pair: after solving, the median deviation of a pair is **0.7/1000 em**. In other words, the model is right and there was no kerning at all. **The font therefore has no kern table.**
- The same test settles the ligatures: ſ + i, f + i, ff + i keep exactly the spacing that their separate widths predict. They are separate sorts whose hook hangs over the i. fl, ff, ſſ, ſt, ct break the rule and are real ligatures. **Trade-off:** no fi ligature in the font although every modern book face has one; the f touches the dot of the i here and there. So does Froben's.
- One number cannot be measured from pairs: how the space is divided between the left and right side of all letters at once. I fixed it by asking that letters with two similar sides (o, x, l, n, u, H, I, O, M, T, V, A) sit in the middle on average.
- **Word space: 139.5 units. The next peak is at 277.2, twice that.** The compositor used one kind of space and doubled it where a line had to be filled. The font's space is 140.
- Round letters have more air than straight ones, the reverse of modern practice. Kept.
- Body: ascender 700, descender -300, no line gap. The line pitch of the book equals 1000 units, and the tallest and deepest letters exactly fill it. So `line-height: 1` reproduces the page. **Trade-off:** many programs' default settings will look very tight. That is what solid setting looks like.
- Sides without enough evidence are borrowed from sides of the same shape: K, k, X, Y, Z, and a few heading capitals. Marked "borrowed" on the evidence page.

## 6. Things the averages revealed

- **O is a Q without its tail.** The O has the same body width as the Q (812 and 804 units), its bowl correlates 0.993 with the Q's bowl, and there is a small stub at the bottom exactly where the tail begins. The O was made from the Q, and the stub was never cleaned off. It is in the font.
- **There were two kinds of H.** In about 185 of 261 cases the serifs on the left are cut off flush with the stem and the body is 66 units narrower. The common one is the default `H`; the one with whole serifs is `H.alt` (stylistic set 5).
- **Two kinds of *que*,** one with a curved foot and one with a flat foot. Same treatment.
- **There were five kinds of hyphen**, and I first saw only two. Setting an unseen page (folio 192) with the font showed all its hyphens in the wrong place, which led to a separate search through all line ends (`tools/hyphens.py`, 1,803 found): short sloped (560), middle sloped (159), long sloped (146), short steep (367), long steep (571). My first version had averaged different ones together. The short sloped one is now the default hyphen, the long steep one is stylistic set 4, the long sloped one set 6 and also the en dash. All five are in the font under `salt`.
- All other letters split into one cloud, not two: one punch each.
- The two -rum sorts are used side by side for no visible reason. ꝝ is the default, ꝶ is stylistic set 3.

## 7. What Froben did not have

The font has to survive modern text, but any new drawing would be invention. The rule I settled on: **supplement glyphs are assembled from pieces of Froben's sorts, never drawn.**

| Glyph | Made from |
|---|---|
| j | head and dot of the i, tail of the ij sort |
| v | the y, tail cut at the baseline |
| w, W | two v, two V, as printers did it |
| J, U | the I and the V. In 1516 these were the same letter |
| : ; | period twice; period above comma |
| ' " and curly quotes | raised commas |
| ! | long steep hyphen above a period, as the *punctus admirativus* was written |
| en and em dash | the long sloped hyphen, once and twice |
| small capital K, Z | text capitals, scaled to the heading fount with the lost weight restored |

- **Trade-off:** "Jupiter" is set as "Iupiter" and "United" as "Vnited" by default. A drawn J and U would be friendlier, but they would be mine and not Froben's. They are the first thing to add in the editor if you want them.
- **Trade-off:** no accented letters beyond the tildes, no currency signs, no brackets. Missing characters fall back to another font.
- In the UFO every glyph is color-marked: green for Froben's, orange for supplement.

## 8. Behavior

Typing modern text gives the letters you typed. The spelling of 1516 is a switch, not a default.

- `liga` (on): ct, ſt, ſſ, ff, fl.
- `ss01` / `hist`: long s except at word ends, u for v, i for j, final ii as ij.
- `ss02`: scribal contractions (que, quam, qui, quod, per, pro, -rum, -us, -tur, tilde for m and n). **Trade-off:** Froben's compositors used these to fill lines, not by rule. The feature applies them everywhere, which is denser than any page of the book.
- `ss03` other -rum, `ss04` steep hyphen, `ss05` second castings, `ss06` long sloped hyphen, `salt` all alternates.
- `smcp` / `c2sc`: the capitals of the heading fount. **Trade-off:** calling them small caps is a modern idea. They are a different fount, 0.7 of the height of the text capitals. In the running heads they are spaced by 60 units, so `letter-spacing: .06em` gives the original look.
- Numerals are at their printed size relative to the text. **Trade-off:** they look small next to the lower case. Scaling them would have been a readability fix.
- `dlig`: ae and oe become æ and œ. Off by default because the font cannot know that *aer* has two syllables.

## 9. Tools

- Python for image work and building (NumPy, OpenCV, fontTools, ufo2ft). **Trade-off:** I would normally choose JavaScript here, but there is no comparable font toolchain. Everything on the web side is plain JavaScript without dependencies.
- Source of truth is the UFO in `sources/`, readable by any font editor.
