# Progress log

A typeface drawn from one book: Desiderius Erasmus (ed.), *Novum Instrumentum omne*, Johann Froben, Basel, February/March 1516.

Ordered by subject, not by date; section 12 tells what the second round changed, section 17 how one font became a family of two. Sections 1 to 16 are about the cut now called **OG**. Decisions that cost something are marked **Trade-off**.

## 1. Finding the source

- The linked image (`Erasmus_hieronymus.jpg`, Wikimedia Commons) is **not a page of the *Novum Instrumentum***. It is the opening of Erasmus's *Eximii doctoris Hieronymi Stridonensis vita*, from Froben's edition of Jerome, also 1516. Same press, same year.
- The *Novum Instrumentum* itself is on archive.org in two independent copies:
  - **SI**: Smithsonian Libraries, `nouuminstrument00eras`, 592 images, about 3000 x 4500 px, color, very even lighting. Main source.
  - **ROMA**: Biblioteca Nazionale Centrale di Roma (Google), `bub_gb_wd8jyWdVYRYC`, 1040 images, about 2500 x 3700 px. It includes the *Annotationes*, which SI lacks. Used as a cross-check, and for the shapes of K, k and Y (section 3).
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
- Scribal sorts: que, quam, qui ꝗ, quod ꝙ, Quod (a Q with a hook in its tail), per ꝑ, pro ꝓ, ver ꝟ, two forms of -rum (ꝝ and a small capital ꝶ), -us ꝰ, -tur, d and l with a hook, đ.
- Punctuation: period (a lozenge), comma, question mark, parentheses, and several hyphens, sloped and steep, which stand only at line ends. A colon turns up 28 times, a semicolon once (section 6).
- Old-style numerals, only in the folio numbers, much smaller than one would expect: the 1 is shorter than the x-height.

## 3. Network and sources: what was and was not used

- The default sandbox could not reach the image hosts. A dedicated environment with archive.org's IIIF server and Wikimedia allowed solved that.
- All 580 printed pages of SI at full resolution went into the measurements. One more page, scan 224, was kept apart for the test in section 10. (The first round used 229 pages plus the running heads of the rest.)
- **Trade-off:** ROMA helps to shape three letters only: K, k and Y, which the whole book prints four times each. ROMA has fewer pixels per letter (a line is 66 px high against 84) and stronger JPEG compression, so I tested what it adds. I built 33 common letters from only a few prints and measured how far each came out from its real average (`tools/measure/rome.py test`):

  | Built from | Error, units |
  |---|---|
  | 4 SI prints | 3.8 |
  | 4 ROMA prints, sharpened | 4.8 |
  | 4 SI + 4 ROMA, sharpened | 3.1 |
  | 8 SI prints | 2.7 |

  So a second copy helps when there are four prints and nothing else, and not when there are more. The price of the rule is that all other shapes come from one physical copy.
- Scans and intermediate files are not in the repository (about 5 GB). `tools/run.sh` downloads them again and rebuilds everything.

## 4. Method: average the metal, do not trace one letter

Tracing one good-looking letter gives you paper fiber, one inking and one damaged sort. So the font is built from *all* letters.

1. Pages are flattened and deskewed, lines found, ink split into connected blobs.
2. Blobs are matched against templates that I labelled by eye from clustered contact sheets. Result: **about 700,000 letters identified**, running heads included, from 77,000 i's down to 4 k's. Another 85,000 blobs matched too poorly (dirt, broken or touching letters, Greek at the column edge) and were left out.
3. Every instance is registered to the running average of its class with sub-pixel accuracy (Lucas-Kanade, 5 rounds). Median correlation with the class average: 0.974.
4. The clearest impressions of each class, at most 360, are stacked at six times scan resolution. Where there are more than 400 they come from the better half, otherwise from the better three quarters. The **median** of the stack is what most impressions agree on. Dirt, broken serifs and fiber vanish; the wear and ink spread they all share stay.
5. The 50 % ink edge of that median becomes the outline. A dynamic program places the fewest cubic segments that stay within 1.6/1000 em of the edge.

Decisions:

- **The printed letter, not the punch.** The outlines include ink spread and the rounding of press on damp paper. **Trade-off:** set large, the letters look soft and dark, with no sharp serif anywhere. Subtracting a guessed ink gain would give a crisper font, but that would be my opinion about Froben's punches. The page is the evidence. (That opinion now exists as a second cut, next to this one: section 17.)
- **Nothing harmonized.** Stems of n and m differ slightly, serifs differ per letter, curves are not symmetrical. All kept. **Trade-off:** no hinting-friendly alignment; small sizes on low-resolution screens look uneven, as in 1516.
- **Median instead of mean.** The mean smears outliers into gray halos. The median loses real minority features, which is why the check in section 6 was needed.
- **Smoothing follows the measured error.** I split the impressions of each letter in two halves, averaged both and compared them. The error of a common letter is about **0.5/1000 em**, that of letters with 25 to 70 prints about 1.5, and of the rarest that can be split up to 2.8 (`research/halves.json`). It falls with the square root of the number of prints, as noise should. The curve fit is allowed to smooth away detail of that size and no more. So the waisted stem of the F stays (both halves have it), the fine jitter along it does not.
- **Even inking for rare letters.** Letters found only in margins and signature lines are printed more heavily there. For letters with under 60 impressions I measured how much heavier their neighbors are than their own averages and took that amount off. This matters for K (2.7 units per side), Y (2.5) and above all X (8.3, half from the I and V of the same chapter numbers and half from the X's in signature lines). **Trade-off:** a correction, but one that comes from measurement, and it is listed per letter in `research/impression.json`.

## 5. Spacing: recovering the metal

Letters in a word stood body against body. So the distance between two neighbors is always (right part of the first) + (left part of the second), and the cast widths can be solved from the page.

- 497,597 pairs of neighbors, 792 kinds of pair: after solving, the median deviation of a pair is **0.7/1000 em**. In other words, the model is right and there was no kerning at all. **The font therefore has no kern table.**
- The same test settles the ligatures: ſ + i, f + i, ff + i keep exactly the spacing that their separate widths predict. They are separate sorts whose hook hangs over the i. fl, ff, ſſ, ſt, ct break the rule and are real ligatures. **Trade-off:** no fi ligature in the font although every modern book face has one; the f touches the dot of the i here and there. So does Froben's.
- One number cannot be measured from pairs: how the space is divided between the left and right side of all letters at once. I fixed it by asking that letters with two similar sides (o, x, l, n, u, H, I, O, M, T, V, A) sit in the middle on average.
- **Word space: 139.8 units. The next peak is at 277.3, twice that.** The compositor used one kind of space and doubled it where a line had to be filled. The font's space is 140.
- Round letters have more air than straight ones, the reverse of modern practice. Kept.
- Body: ascender 700, descender -300, no line gap. The line pitch of the book equals 1000 units, and the H (708) and the p (-276) just about fill it. A few hooks and tails reach further, as they did on the page, where they sometimes touch the next line. So `line-height: 1` reproduces the page. **Trade-off:** many programs' default settings will look very tight. That is what solid setting looks like.
- Sides without enough evidence are borrowed from sides of the same shape: K, k, X, Y, Z, and a few heading capitals. Marked "borrowed" on the evidence page.

## 6. Things the averages revealed

- **O is a Q without its tail.** The O has nearly the same body width as the Q (815 and 799 units), its bowl correlates 0.993 with the Q's bowl, and there is a small stub at the bottom exactly where the tail begins. The O was made from the Q, and the stub was never cleaned off. It is in the font.
- **There were two kinds of H.** In 429 of 586 cases the serifs on the left are cut off flush with the stem and the body is 66 units narrower. The common one is the default `H`; the one with whole serifs is `H.alt` (stylistic set 5).
- **Two kinds of *que*,** one with a curved foot and one with a flat foot. Same treatment.
- **There were five kinds of hyphen**, and I first saw only two. Setting an unseen page (folio 192) with the font showed all its hyphens in the wrong place, which led to a separate search through all line ends (`tools/measure/hyphens.py`, 4,661 found): short sloped (1,443), middle sloped (391), long sloped (350), short steep (968), long steep (1,509). My first version had averaged different ones together. The short sloped one is now the default hyphen, the long steep one is stylistic set 4, the long sloped one set 6 and also the en dash. All five are in the font under `salt`.
- **The colon exists after all.** For most of the work this log said the Latin has none. Then I looked again at the linked Jerome page, saw *abuti : nempe*, and searched all lines and running heads for one lozenge above another: 28 finds (`tools/measure/colons.py`), such as *dicẽs:*, *Hic est Christus:*, SECVNDVM MARCVM:. In 25 of them the lower dot is sharp and wider than a period, and the upper one is different every time: a ring, a few specks, once nearly whole. Ink that varies like that points to a dot that stood slightly too low in the metal and touched the paper only by chance. (I first wrote that its left half was missing. That was true of many prints, not of the sort.) The other three, on scans 300, 335 and 577, are clean and have dots of period size. **Trade-off:** the default colon has the ragged upper dot, because that is what the book shows; the clean one, two periods as far apart as on scans 300 and 335, is in stylistic set 5. The common colon hangs about 60 units below the feet of the heading capitals but stands level with the text, so it came from the text case, and the two founts did not share a baseline.
- **One sort was misread by me.** A Q with a small hook in its tail, found 33 times in the whole book, I first took for *Quia*. All contexts say *Quod*: *Quod si sal infatuatum* (Luke 14), *Quod si filii* (Romans 8), *Quod si quis non obedit* (2 Thessalonians 3). Once it carries a tilde and means *Quam*.
- **The semicolon is Greek.** The Latin has exactly one, in Acts 17: *ad Athenas ; & accepto mãdato* (scan 324). The same mark stands all over the facing Greek column, where it is the question mark. So on that one line somebody reached into the wrong case. The font uses its shape, averaged from 139 prints, nearly all of them in the Greek (`tools/measure/semicolon.py`). It replaces the one I had assembled from a comma and a period.
- **Some letters were cast twice.** Measured over the whole book, the right side of S, Q, M, B, ꝗ, ꝓ and u comes in two widths, 18 to 46 units apart. Both kinds stand on the same pages, before the same letters, and their faces differ by only 3 to 6 units, where noise explains about 2 (`tools/measure/castings.py`). So: same punch, a second casting on a wider body. For S it is 37 % of all prints, for u 6 %. **Trade-off:** the font has the commoner, narrower body. The percentages are on the evidence page.
- **Paul came from another case.** Several sorts exist in two or more versions (hyphens, H, que, -rum, and the double castings above), mixed in the case. I asked which single stretch of pages has a mix that differs most from the rest, from the letters alone (`tools/measure/cases.py`). Answer: scans 356 to 517. Paul's letters, Romans to Hebrews, are scans 357 to 516. The gain in log likelihood is 182; in 60 trials with the pages shuffled it never passed 32. The long sloped hyphen decides most of it: 285 of 529 sloped hyphens before Paul, 2 of 89 in Paul, 62 of 116 after him. Wide S's drop from 44 % to 19 %, steep hyphens rise from 49 % to 66 %. The book fits: at Romans the page numbers restart at 1 and the signatures at a, and James opens a new gathering (o). **My reading, not a measurement:** a second compositor with his own case, probably working at the same time. I could not check what the literature says; the chapter I wanted (Patrick Andrist in *Basel 1516*, Mohr Siebeck) is on a server this environment cannot reach. For the font nothing changes: the letters are the same sorts in another mix.
- **The Greek agrees about Paul.** Added after section 15, where most accented Greek letters turned out to exist in two or three versions. That makes a second, independent test of the case of Paul: 52,994 prints of 22 Greek letters, no Latin (`tools/measure/greek_cases.py`). Asked for the one break after which the mix differs most, they answer scan 357, give or take one page. That is page 1 of Romans, the same place the hyphens and the wide S's pointed at. The gain in log likelihood is 97; with single pages shuffled it reached at most 46 in 40 trials, with blocks of twelve pages 59. Asked for more breaks, 357 is always among them. The third version of ὑ makes up 103 of 894 before Romans and none of the 404 in the 78 pages after that.
  - **The other end is not the same.** The second break is scan 435, in the third chapter of Galatians, where the mix goes about halfway back; after Hebrews it is close to the old one. In the Latin the change lasts until scan 517. **My reading, not a measurement:** two stocks of Greek that slowly mixed as finished pages were distributed back into the cases.
  - Weaker breaks, such as scan 165 in Luke, gain 56 or less. That is above shuffled single pages, but within what a first or second break can gain with shuffled blocks (59 and 76). I leave them out.
- **Page 154 is numbered 451,** the figures in reverse (scan 516).
- **Most nines are sixes.** The two-halves test of section 4 gave the 9 three times the error its 48 prints should have. The reason: two shapes had been averaged into one. One has a steep tail (26 prints), the other a flat tail (37), and the flat one is a 6 turned upside down: laid over the turned 6 it correlates 0.983, where the 6 agrees with itself at 0.991 (`tools/measure/nines.py`). Probably the case was short of nines. The version of round one had a blend of both, a 9 that never existed. **Trade-off:** by the rule "the commoner one is the default" the turned 6 would win. I made the real 9 the default anyway, because the other sort is already in the font, as the 6. It is `nine.alt`, in stylistic set 5.
- All other letters split into one cloud, not two: one punch each, one casting. ꝓ came closest to an exception, but its two groups flow into each other: the same sort, with the overhanging loop filed or worn to different lengths.
- The two -rum sorts are used side by side for no visible reason. ꝝ is the default, ꝶ is stylistic set 3.

## 7. What Froben did not have

The font has to survive modern text, but any new drawing would be invention. The rule I settled on: **supplement glyphs are assembled from pieces of Froben's sorts, never drawn.**

| Glyph | Made from |
|---|---|
| j | head and dot of the i, tail of the ij sort |
| v | the y, tail cut at the baseline |
| w, W | two v, two V, as printers did it |
| J, U | the I and the V. In 1516 these were the same letter. Two others behind a switch: section 20 |
| ' " and curly quotes | raised commas |
| ! | long steep hyphen above a period, as the *punctus admirativus* was written |
| en and em dash | the long sloped hyphen, once and twice |
| small capital K, Z | text capitals, scaled to the heading fount with the lost weight restored |

- **Trade-off:** "Jupiter" is set as "Iupiter" and "United" as "Vnited" by default. A drawn J and U would be friendlier, but they would not be Froben's. Since version 2.1 there are two behind a switch, `ss07`, see section 20.
- This table is the first round. Accented letters, signs and brackets came later by the same rule, see section 15.
- In the UFO every glyph is color-marked: green for Froben's, orange for supplement.

## 8. Behavior

Typing modern text gives the letters you typed. The spelling of 1516 is a switch, not a default.

- `liga` (on): ct, ſt, ſſ, ff, fl.
- `ss01` / `hist`: long s except at word ends, u for v, i for j, final ii as ij.
- `ss02`: scribal contractions (que, quam, qui, quod, Quod, per, pro, -rum, -us, -tur, tilde for m and n). **Trade-off:** Froben's compositors used these to fill lines, not by rule. The feature applies them everywhere, which is denser than any page of the book.
- `ss03` other -rum, `ss04` steep hyphen, `ss05` second castings (H, que, colon, the turned 6 as 9), `ss06` long sloped hyphen, `ss07` a J and a U of their own (section 20), `salt` all alternates.
- `smcp` / `c2sc`: the capitals of the heading fount. **Trade-off:** calling them small caps is a modern idea. They are a different fount, 0.7 of the height of the text capitals. In the running heads they are spaced by 60 units, so `letter-spacing: .06em` gives the original look.
- Numerals are at their printed size relative to the text. **Trade-off:** they look small next to the lower case. Scaling them would have been a readability fix.
- `dlig`: ae and oe become æ and œ. Off by default because the font cannot know that *aer* has two syllables.

## 9. Tools

- Python for image work and building (NumPy, OpenCV, fontTools, ufo2ft). **Trade-off:** I would normally choose JavaScript here, but there is no comparable font toolchain. Everything on the web side is plain JavaScript without dependencies.
- Source of truth is the UFO in `sources/`, one per cut, readable by any font editor.
- `tools/measure/` goes from the scans to averages and numbers, `tools/draw/` from there to the fonts, `tools/site/` to the pages. `tools/run.sh` does everything, `tools/redraw.sh` only the drawing.

## 10. Is it right? Checks

- **An unseen page.** Folio 192 (scan 224, the beginning of John) was left out of all measurements. I typed its 32 lines by hand, set them in the font, placed only the first letter of each word and laid them over the scan. 77 % of the font's area falls on printed ink and 82 % of the printed ink is covered, with 2 px tolerance. What is left is mostly the uneven edge of the ink and loose spacing inside a few words. This test also exposed the wrong hyphens.
- **Another book.** The page you linked, from Froben's Jerome of the same year, played no part in the font. Ten lines of it, typed by hand and placed word by word where they fit best (`tools/measure/jerome.py`): 99.5 % of the font's area falls on ink and 95 % of the ink is covered, with 1 px tolerance. This is a milder test than folio 192: the scan is smaller (1 px is 29 units), the inking heavier, and the computer chose the best place for every word. But every word has its original length and shape. It is the same type.
- **Letter by letter.** On five pages, 6,822 letters: the median distance between where the font puts a letter and where it was printed is 4.2/1000 em (about a third of a pixel in the scan), 90 % lie within 18.2, with no drift (0.12). Unlike folio 192, these pages were also measured to make the font.
- **Font files.** All three pass the OpenType Sanitizer that browsers use. fontbakery's universal profile leaves these complaints, which I accept: no kerning (there was none), no capitals for the scribal letters such as ꝑ and ꝗ (there were none), minus and multiplication signs of different widths, OTF and TTF carry the same name (two formats of one font).
- **Web tools.** 27 automated tests, most of them for both cuts. Among them: every character of twelve Latin code pages has a glyph, a letter typed as letter plus mark gives the accented one; the OTF written by the editor equals the sources glyph by glyph, and fontTools can read it; the UFO export opens and compiles; saving to the sources rebuilds the font.

**Lens:** all this measures fidelity to the *print*. It says nothing about what the punchcutter had in mind, and nothing about whether the font reads well.

## 11. Pages and editor

- Four pages: specimen, making of, evidence, editor. Red is always the print of 1516, blue the font, black (white at night) where they agree.
- **Trade-off:** plain scripts instead of modules, and data as `.js` files. Less elegant, but every page opens by double-clicking, without a server.
- **Trade-off:** I wrote the editor's OTF and UFO export in JavaScript instead of loading a font library. It has no dependencies and works offline, but it does only what this font needs. Fonts from the browser keep overlapping contours; the build script removes them.
- **Trade-off:** the editor changes existing letters and cannot add new ones. To give J a shape of its own: open J, *Detach*, draw. For a new character, add it to the UFO in another font editor.
- Edits are kept in the browser (localStorage). With `node web/serve.mjs`, *Save to sources* writes them into the UFO. That server listens on this computer only, refuses requests from other sites and accepts only glyphs that already exist.
- `tools/site/artifact.mjs` packs the pages for claude.ai, where they run in a sandbox: one frame around the four pages, with downloads passed through it. Tested in a sandboxed frame here, not in the live viewer.
- The pages also run on GitHub Pages or any static host, straight from the repository. **Trade-off:** the address ends in `/web/` and the scripts and sources can be opened there too. A build workflow would give a cleaner address, and one more thing that can break. `.nojekyll` makes GitHub serve the files untouched.
- Interface text is Helvetica. **Trade-off:** Frobe in the headings only, because it is small and dense in running text at screen sizes.
- The headings show the font without help: "Use it" reads "Vse it", because the U is a V.

## 12. The second round

The first version was finished with one admitted weakness: rare letters that rested on very few prints. This round went after that.

- **The whole book instead of a sample.** 580 pages instead of 229. Common letters did not change visibly; rare ones have two to four times the evidence: X 38 averaged prints instead of 20, Z and *Quod* 25 instead of 12, *ver* 12 instead of 5, đ 40 instead of 10, F 116 instead of 46.
- **K, k and Y from two copies**, see section 3. The first version used two of the four K's, because on the others the thin arm seemed to be missing. In ROMA all four are whole. The arm had not been lost, it was badly inked, and printed as loose specks that my program had left out. Those specks are now collected for all rare letters.
- **What I had wrong:** the colon ("half its upper dot is missing"), the semicolon ("never"), the 9 (a blend of two sorts), and "one body per letter". Sections 6 and 7 are corrected.
- **Bugs found on the way.** On four pages the scale was measured wrongly, by 2 % on scan 471, one of the four with a k. And rebuilding from scratch would have pulled the test page into the measurements; it is now excluded by name (`tools/measure/pages.py`).
- **Trade-off:** more prints also means more bad prints. The limits for what counts stayed the same, so for common letters the extra pages only give a wider choice of clear impressions, not a longer list.
- **Nothing left to find.** I grouped the 26,661 shapes that fit no known letter well and looked at all 256 groups: touching letters, broken letters, folio numerals and Greek. Two looked new and were not (the top of the question mark, and the Greek psi). So the font has every sort of the Latin text that this method can find.
- **What did not change:** the score on the unseen page, 77 % and 82 %. What is left there is the edge of the ink on one particular page, and no font can predict that.

## 13. License

- The font is under the SIL Open Font License 1.1, the site and all supporting code under MIT. The license is stated in `OFL.txt` and `LICENSE`, inside the font files, in the UFO and on the pages.
- **The copyright line** names "The Frobe Project Authors", the usual form for open fonts, so that later contributors are covered. It claims the outlines and the code, not Froben's design, which is in the public domain.
- **Trade-off:** no reserved font name. With one, nobody could call a changed version Frobe, but that also covers subsets and conversions, which every web font service makes. Without one, a changed font may carry the same name.
- **The scans:** Smithsonian marks its copy "Public domain", the copy from Rome carries the Public Domain Mark. The crops on the pages are therefore not claimed under either license.

## 14. The longer making-of

- The page now has two parts: how the font was made, with one word (*sanctis*, scan 501) followed from photograph to outline, and what turned up on the way. All pictures and numbers come from the scans through `tools/site/web_data.py`; nothing on it is redrawn or simulated.
- Section 6 had one gap: I had noticed that the wide S comes and goes through the book, but not asked why. Looking for material for this page led to the second case.
- **Trade-off:** the page is about twice as long. A list of links at the top makes up for it. The two -rum sorts and the untouched details of ꝓ stay in this log.

## 15. Accents and signs

A gap analysis put this first: the font could set Latin and English, but not *café*, *Größe* or an e-mail address. It now has 567 glyphs instead of 151. 128 are Froben's Latin, 21 come from his Greek, 418 are assembled.

**Where the accents come from.** The Latin has no accents, but the Greek in the facing column has them on nearly every word, from the same press and in the same size. `tools/measure/greek.py` finds 194,813 marks above the Greek letters on 549 pages and pairs 181,966 of them with their letter; 70,062 clean ones with a single mark remain. Up to 360 of each are averaged, as in the Latin.

- **Each vowel has an accent of its own**, in shape, slant and distance. So the Latin vowels take the accent of their Greek sibling: á from ά, é from έ, í from ί, ó from ό, ú and ý from ύ, ẃ from ώ, consonants from ή. Distance and sideways offset over the letter come along. The size fits by itself: letter, gap and accent add up to about the height of the b.
- **Accented letters were cut in several versions.** I first wrote here that over one letter the accent never moves. That was wrong, or half of it. Before putting it on the page I checked it over all prints, and for some letters the accent moved a lot. Plotted, the places form two or three clumps (`tools/measure/greek.py label`). Each clump spreads by about 7.6 units; the dot of the Latin i over its stem, certainly one piece of metal, spreads by 7.0 (`control`). So nothing was loose. And the averages of two clumps differ in the letter as well as in the accent: they share 66 to 88 % of their ink, where two halves of one clump share about 95 % (`compare`). Of 33 accented letters with more than 300 clean prints, at least 22 were cut twice, two of those three times (ἀ and ὑ). Where only the accent differs I do not count a second punch: it can be a worn tip, as in ό.
- **What it changed.** My first averages had blended these versions, and they looked perfectly sharp. Now each accent comes from the most common version alone.
- **Two forms of τὸ** are cast on one piece each, one with a looped tau. I had taken the looped one for another word until I looked at it in context (*εἰς τὸ ἀκοῦσαι*, *κιβωτὸν*).
- **οῖ is one sort.** In 55 places the circumflex sits on the ο and reaches over the ι.

**What became what.**

| Mark or letter | Made from |
|---|---|
| acute, grave, diaeresis, µ | the Greek, as printed |
| circumflex, caron | acute and grave of ι, leaning together or apart. A circumflex is a rise and a fall |
| tilde | the scribal tilde of the Latin |
| ring | the breathings of ὡ and ὀ, closed |
| cedilla, ogonek | the smooth and the rough breathing, hung below |
| breve, macron, double acute | half of the circumflex of ᾶ; a hyphen laid level; the acute of ι twice |
| dot accent | one dot of the diaeresis |
| comma below | the comma |
| ø ł ħ ŧ | the letter and a hyphen. đ was in the case already, in *quod* |
| ß, þ, ð, ŋ | ſ and 3; p with the ascender of the b; o and two hyphens; n with the tail of the ĳ |
| § ¶ @ * | two s; the q raised and filled, with two steep hyphens; a in an opened O; six acutes |
| $ € ¥ | capitals of the heading fount and two strokes, all of them hyphens |
| £ ¢ | a shortened f on the foot of the heading L; c and two short hyphens |
| [ ] # + = < > \| | hyphens |
| { } | halves of the parentheses |

**Trade-offs**

- **Assembled is not measured.** 418 of 567 glyphs are now mine in the sense that I chose the pieces. They are orange in the UFO, blue on the specimen page and listed apart on the evidence page. Someone who wants only 1516 can filter by that color.
- **Accents over capitals** have no model in the book: Greek capitals carry theirs in front. They stand closer than over small letters, stick out of the type body all the same, and can touch a descender when lines are set solid. Making the capitals smaller would have avoided that, and changed Froben's letters.
- **Ü is a V with two dots**, Ú a V with an acute, Ĵ an I with a circumflex. That follows from U being V and J being I. German capitals suffer most: "Übung" reads as "V̈bung".
- **The dot accent is not the dot of the i.** That was the obvious piece, but it slants, and ż could not be told from ź. The dots of the Greek diaeresis are round.
- **ẞ is two S.** The capital ß is younger than the rule that it is written SS.
- **Scaled pieces.** Most pieces are moved, turned or cut. ª º ™, the R in ® and the braces are scaled, with the lost weight restored as far as possible.
- **Scaled pieces were too heavy at first,** by about 6 units a stem in the small K, where a letter loses 7 to 10 between OG and Punch. A sign was wrong: the ink a small piece would have had was added where it should have been taken off. Found while drawing the J, corrected in version 2.2. The small K went from 92 to 86, next to 79 to 89 for H, R and L. Also corrected: the small Z and its accents, ª º ® ™ and the brace. **Exception:** the small J of `ss07` keeps the weight it had (85), because it stands next to the small I, which is 90.
- **Euro, dollar and @ are anachronisms** in any drawing. They are kept plain, and as dark as the letters around them.
- **Not included:** Vietnamese, with its stacked accents, and the Greek and Cyrillic alphabets.
- **The lines keep their height.** The taller glyphs raise only the clipping limit of Windows, from 756 to 998. An old Windows program that takes its line spacing from there will set lines wider than before.

**Lens:** the choice of pieces follows the shape of a sign, not its history. An Icelander, a Pole or a Maltese printer of the time might have cut these letters quite differently.

**On the page.** The making-of shows the clouds of all 33 letters in one table, with the dot of the Latin i as the yardstick, and the averages behind each clump. Dots are colored by letter: clumps of one color share the letter and differ only in the accent. **Trade-off:** each field shows at most 450 dots, drawn at random, so that the page stays light.

## 16. The video

`docs/frobe-video.mp4`, 26.4 seconds, for X: the page, one g from 360 prints, ink and font on top of each other, the O laid over the Q, both spellings, twelve languages, the editor, the address. Made by `tools/site/video.py` (the pictures of the g, needs the scans) and `tools/site/video.cjs` (everything else).

- **Nothing in it is mocked up.** The g is the same crop from 360 places in the book, each new print fading into the mean of those before it. The outline drawn over it is the glyph in the font. The editor is the real one, driven by a mouse.
- **Length.** The first version took 16.9 seconds and was too fast to read. Of the ten seconds added, six went to longer shots and almost four to a new one, the O that is a Q without its tail.
- **Trade-offs:** 4:5 portrait, because it fills more of a phone than a wide picture, at the cost of narrow borders on a desktop. No sound, so every shot has to explain itself in a caption. The first picture is a complete one, since it can end up as the still. The captions are set in Frobe and avoid w, J and U, which Froben did not have.

## 17. The family: OG and Punch

The request: keep the font as it is as "OG", a picture of what is in the book, and add a variant that is a bit sharper. Averaging many prints makes a letter a little fatter and all its corners a little round, while the cutter may have had straight lines and corners in mind. Middle ground: the O should keep its stump.

So there are two cuts with the same 567 characters and the same widths. **OG** is version 1.1 with a new name, and not one outline changed. **Punch** is an estimate of the metal.

### What the prints say about it

All numbers are thousandths of the type size (`tools/measure/ink.py`, `research/ink.json`).

- **The prints of one letter differ a lot in weight.** The edge moves in and out with a standard deviation of 4.0 to 5.2 per side, depending on the letter.
- **Light prints are not sharper. That was a surprise.** I sorted up to 1,500 prints of nine letters from light to heavy and averaged them in eight groups. If ink were what rounds the corners, the lightest group should have the sharpest ones. But 46 of 51 outer corners come closer to a point in the *heaviest* group: the middle distance to the crossing of the two edges falls from 18.5 to 12.7. The 34 inner corners stay at about 8. The likely reason is that the tip of a serif hardly touches the paper in a light print. So the metal had sharper corners than the average, which is what the request supposed.
- **The scan is only part of it.** A stem edge in a single print is blurred by about 6 units. That explains some 5 of the 18 units at a corner. The rest is ink, paper and wear.
- **One amount of rounding explains all corners.** I undid the rounding for eight amounts, let the edges run on until they crossed, rounded the result by the same amount and laid it over the average. At 5, outer corners stick out by 2.0 and inner ones are 2.8 too open. At 12 it is 0.3 and 0.4, at 14 nothing is left, for 101 outer and 58 inner corners in 14 letters.
- **The g has a hairline.** Its two halves are joined by a line that shows in 49 % of 1,500 prints: 26 % of the lightest fifth, 77 % of the heaviest (`tools/measure/link.py`). The median of all prints has a gap there, by a hair, and OG with it. Ink can bridge a gap, but it would hardly do so in a quarter of the lightest prints, and the line has a direction, like a stroke of the pen. Punch has it back, drawn from the prints that show it.

### How Punch is drawn

`tools/draw/punch.py`: (1) the average is treated as a sharp shape blurred by 12 units, and that blur is undone with as few bends as the evidence allows; nobody tells the program where the corners are. (2) Where the direction turns within a few units, there is a corner. (3) Some ink is taken off. (4) Between two corners comes a straight line if it stays within 3 units, otherwise the fewest curves. The edges are carried on until they meet.

Printed again, a Punch letter is 1.2 units away from the average print on average (the median over all letters; the worst is x of the heading fount, 3.1, known from seven prints). So the prints allow this shape. They do not prove it.

Decisions:

- **12 and not 14 units of rounding.** 14 fits the corners as well, but from about there the sharpened letters start to grow horns, which are noise blown up. **Trade-off:** corners a trace rounder than they may have been.
- **5 units of ink off either side of a stem.** The one number the book cannot give: no print shows how wide the metal was. I took the difference between an average print and one in the lightest tenth, about 10 per stem. **Trade-off:** a reasoned guess. Punch is lighter than OG on the page, and how much lighter is my choice.
- **Thin strokes lose less, and less than measured.** In a light print, the back of the e is 10.6 thinner and its bar 6.5, though the bar is only a third as thick. Punch takes ink off in proportion to the thickness, so the bar loses 3 to 4. **Trade-off:** by measurement hairlines should be thinner still. They would break up in small sizes.
- **Nothing is made regular.** The n and the m still have their own serifs, stems still lean a little. Only a line that is less than 2 degrees off upright or level is made so. The O keeps its stump and the k its flourish. **Trade-off:** next to a modern revival, Punch is still uneven.
- **19 notes by hand.** The table `HAND` at the top of `punch.py` lists every place where I overruled the rules: small rings that they read as polygons, the feet of p, q, þ and que, which are round even after the ink is taken off and stay round, corners that noise made up in rare letters. Everything else follows from the numbers above.
- **Same widths as OG.** The metal body does not get narrower when the ink comes off. So a text keeps its line breaks in both cuts, and Punch looks a little more openly spaced. **Trade-off:** none tightened, although a modern foundry would.
- **The colon of Punch is two periods.** In OG it is the average of 25 colons with a damaged upper dot. That is a flaw in the casting, not an intention.
- **Accents, signs and other assembled letters** are put together again from the sharp pieces, with the same recipes. Scaled pieces are sharpened at full size first, so a small sign has corners as crisp as a large letter.

What came out that I did not expect: serifs end in a flat cut, the dot of the i is a slanted stroke with four corners, the period a lozenge, the tildes look written. Punch needs a fifth fewer points (3,100 instead of 3,900 for the letters from the book), and the files are a quarter to a third smaller.

### Checks

- On five pages, 6,822 letters, both cuts put the letters equally well (median 4.2 units off, same widths). OG covers more of the ink on each page: overlap .535, .593, .377, .368, .367 against .519, .574, .364, .350, .354. That is as it should be. If Punch won this test, OG would not be the print.
- All outlines of OG are the same, glyph by glyph, as in version 1.1.

**Lens:** Punch reads the letters by intention, as the work of a hand that wanted clean edges and had a tool that leaves them. That lens cannot see a corner softened on purpose, and it cannot tell a worn punch from one that was cut like that. OG looks through the other one, the evidence of the page, and does not see the cutter at all. Neither is the "real" Froben.

### The repository

- `sources/Frobe-OG.ufo` and `sources/Frobe-Punch.ufo`, with one feature file for both. Version 2.0. In font menus the family is Frobe, its styles OG and Punch. Programs that only know Regular and Bold show two families, *Frobe OG* and *Frobe Punch*, so that neither replaces the other. **Trade-off:** what was `Frobe-Regular` until 1.1 is now `Frobe-OG`, so documents and style sheets that use the old name have to be changed once.
- **Changes by hand survive a redraw.** `research/drawn_og.json` and `drawn_punch.json` hold a fingerprint of every glyph as the scripts last drew it. A glyph in the sources with another fingerprint was changed by hand and is left alone; all others are drawn again (`tools/draw/hand.py`). This works for every font editor, because nobody has to mark anything. The scripts draw into `work/draft`, so a redraw that breaks off halfway leaves the sources as they were. The evidence page says "changed by hand" where it would otherwise give a measured error. **Trade-off:** a letter changed by hand no longer profits when the method gets better. The script then says so and keeps yours. And a new width goes to that letter only, not to its accented versions.
- The name Punch stands in one place for the tools, `tools/draw/cut.py`. "OG" is the name in the request.
- The pages have a switch at the top that sets everything in the other cut, and the editor keeps separate edits for each. In the editor a letter of one cut can be laid under the other or taken over.
- A test rebuilt the fonts after *Save to sources* only if that happened to work, and it had silently stopped working when the license file was added. Fixed: it now fails if the fonts are not rebuilt.
- **The word Regina with a border you can move** (first page) did not work by finger on an iPhone. An invisible slider lay over the picture. A desktop lets you grab that anywhere, but Safari on a phone moves a slider by its thumb only, and that was out of sight, higher up than the round handle. The picture now follows finger and mouse itself, and the slider is left for the keyboard and screen readers. Swiping up or down over it scrolls the page and no longer moves the border. Tested with touch events in Chromium (`web/test/split.test.cjs`). Safari itself was not available for that.

## 18. In use

The request: a text of today in both cuts, for example the beginning of the New Testament in English and Dutch, and a playful specimen with type in different sizes, colors and directions. Both are on a page of their own, `web/use.html`.

**The book pages.** The first page of the New Testament in the book of 1516 (scan 33) has Greek on the left and Latin on the right. The new pages have English on the left and Dutch on the right: Matthew 1:1-11, and since January 2027 articles 1 to 6 of the Universal Declaration of Human Rights.

- **Which translations.** The ones most people would expect, such as the NIV and the NBV21, are under copyright. I used the *Berean Standard Bible* (public domain) and *Gods Boek* (2025, CC BY-SA 4.0), both from eBible.org. Checked word for word against the source. **Trade-off:** *Gods Boek* is a Flemish translation and less known, but it is Dutch of today and may be passed on.
- **The second opening** was first Matthew 1:18-25. It gave way to the Declaration on request: a text of our own time, from a world Froben could not have known. The words come from the npm package `udhr`, which takes them from the UN's collection of translations, because the site of the UN could not be reached from here. Checked word for word against that package, and the page links to the UN for both languages.
- **Set in another way, on purpose.** Matthew is a classic page: justified, with a red first letter. The Declaration is flush left, with the first sentence 2.3 times as large and the numbers of the articles in blue in the margin. Few words may break, because lines of unequal length do not need it. **Trade-off:** it stops at article 6. With more, the page would get taller than the one of Matthew.
- **One sentence, both cuts** is from article 27, about culture and the arts, which is not in the pages above it. It was a sentence from Matthew about Joseph. **Trade-off:** that one had a J, so the button for the J and U of 1569 changes nothing in this sentence now. It still does in the opening of Matthew.
- Matthew is set as running text; the English source has the family tree in short lines.
- **Set as now:** round s, u and v as today, line height 1.36, justified with hyphens, verse numbers in small old-style figures, running heads in the heading fount. The break points were found with the `hyphen` package and written into the text, so that the lines break the same in every browser that shows the same widths.
- **Two cuts, one text.** The first opening follows the switch, the second is always in the other cut. A test checks that no word moves to another line when you switch.
- **A detail:** in the list of kings, Erasmus has *Asa*, and so does the English. The Dutch has *Asaf*, after older manuscripts that Erasmus did not have in front of him.
- **What modern text shows about the font.** Letters that were not in Froben's case make up 3.1 % of the English on this page and 8.0 % of the Dutch. In Matthew alone it is 3.9 % and 12.0 %: all those names with a J and fathers with a v. Spacing and color hold. What stands out is J as I and U as V: *Iesus*, *Iozef*, *Vriah*. That is right for 1516 and strange today. See the open ends.

**The sheets.** Eight sayings from the *Adagia*, which Froben printed in 1513 without asking and in 1515 with Erasmus in Basel. Each is set to do what it says: man is a bubble, writing on water, up and down, hurrying slowly; as many opinions as heads, nothing too much, truth in wine, know yourself. OG in the spelling of 1516, Punch in that of today.

- They are type, not pictures, so they follow the fonts (`web/js/sheets.js`). The 250 small words in the crowd were packed by `tools/site/crowd.py`. `tools/site/sheets.cjs` takes the pictures in `docs/`; run it again after changing a letter.
- **Trade-off:** I first made mock-ups of products (posters, book covers, a beer label). They showed objects more than letters, and were not what was meant. Gone.
- **Lens:** this is type as image, in the line of Dada and Werkman, where a word looks like its meaning. That lens says nothing about reading for an hour; the book pages are for that.

## 19. Where are the J and the U?

The question: did Froben have a J and a U for other books of those years? Searched on the Internet Archive and e-rara. The text recognition of the archive served to find places, the scans to decide. That was needed: every J and every U it reported before 1569, as far as looked at, was wrong (an I, a long s, a small u, Greek).

| book | press | capitals |
|---|---|---|
| Seneca 1515, Pace 1517, More's *Utopia* 1518, New Testament 1519, Tertullian 1521, *Spongia* 1523 | Johann Froben | 78 words of the kind *Ut, Unde, Ubi* on the pages looked at, all with V. No J, no U |
| *Annotationes* 1527 | Johann Froben | I and V |
| Plato 1561, Augustine 1570, Bertachini 1573 | his son and grandsons | I and V |
| **Ramus, *Scholae in liberales artes* 1569** | Eusebius Episcopius, son of Justina Froben | **U and J**: *Utrum, Unde, Universitas, Jovis, Jacobus*. V only for the consonant |
| Zwinger, *Methodus apodemica* 1577 | the same | I and V again |
| Ramus, *Dialectica* 1585 | the same | small u among the capitals: *CAPITuM, QuAE DuOBuS*. Sentences begin with a small *jam* and *utrum* |

- **The plainest witness** is the page with the Utopian alphabet of 1518. Froben sets his own letters over it: a b c d e f g h i k l m n o p q r ſ t u x y.
- **So it was not a matter of this one book.** I and V each did the work of two letters, in his whole workshop and in the trade at large. McKerrow (*An Introduction to Bibliography*, 1927, p. 310 to 312) gives one capital for I and J and one for U and V as the rule until early in the 17th century. He names Trissino (1524) as an early attempt and the authority of Ramus (1559) as what made the change stick, and describes the first capital U as a small u with its tail.
- **Ramus on the subject,** column 35 and 36 of the 1569 book: the figure of the j was given to the Spanish long ago, "nescio quis", and Louis Meigret had lately proposed it for French; and "Typographi vero nonnulli tacito consensu" had introduced the v.
- **What was not checked:** only some pages of each book were read, and the scans of 1569 are coarse (a capital is some 20 pixels high). "First" means the first found, not the first there was. McKerrow's longer article of 1910 was out of reach.
- **For the font:** there is a model now. A J and a U as an option can follow 1569: his own u, one size larger and with its tail, and his I, hanging below the line. That is no longer a free invention, though it is not Froben's either.

## 20. A J and a U after all

Version 2.1 has both, in both cuts, behind `ss07`. Without it nothing changes: J is the I and U is the V, as in 1516. The rule of section 7 holds here too: pieces of his sorts, moved, turned, cut or scaled.

**What to aim for.** In the two volumes of Ramus I measured the first letter of 28 words with U, 10 with J and 29 with I against the small letters next to it (medians, because some boxes caught a neighbor).

| 1569 | height, x-height = 1 | here |
|---|---|---|
| I | 1.44 | |
| U | 1.27, so 0.88 of the I | 0.88 of the I |
| J | a serif on the left only, a foot that swings to the left and ends in a drop. Some stand on the line, others hang 0.3 to 0.4 below it | hangs 0.55 below the line |

**U** is the u, 1.55 times as large. Enlarged as it is, its stems would be 139 units wide, next to 100 for the I. Taking the same amount off everywhere cut through the thin join between bowl and stem in Punch. So each stroke loses in proportion to its thickness (`lean` in `draw.py` and `punch.py`): thick and thin keep their ratio.

**J** is the I with the right half of its head taken off. Between 310 and 150 units above the line its stem fades into that of the long s, turned upside down and 1.08 times as large. The spur of the long s is cut away.

- **The first J was another one,** and the one I had promised: the whole I with the tail of the ij. It was easier to defend, since that tail is Froben's own j. But it only tapers and hardly turns, and in a word it read as an I that had slipped. The hook of the long s is as much his, and it has the swing and the drop of 1569.
- **The second J was too thin.** It took the long s at 0.8, to keep the hook as short as in 1569. But the stem shrinks along with it: from 101 units at the top to 75 at the foot, and a J that wastes away looks weak next to an I. At 1.08 it stays between 100 and 104 in OG, and at 91 to 93 in Punch.
- **Trade-off:** the larger hook hangs 0.55 of the x-height below the line, where 1569 has 0.3 to 0.4. Weight went before depth. It ends at -230, the same depth as Froben's own j.
- **Trade-off:** the larger hook also reaches farther to the left. After a space or an opening parenthesis nothing touches. After [ and {, in JJ, and in small capitals after a Q or an opening parenthesis, it does. A kern table would solve that, but Froben never kerned (section 5), so there is none.
- **Two hints for Punch** (`HAND` in `punch.py`): follow the wavers less closely, because the rules put a kink under the head, and no corner inside the drop.
- **Trade-off:** the J of 1569 that hangs is lower at the top than an I. This one keeps the full height, because it is his I.
- **Trade-off:** the U is a little lower than the capitals around it. In a line of capitals that looks uneven. Heights up to 684 were tried, and among capitals a taller one looks better. But the U is mostly needed at the start of a word, and there the measure of 1569 is right.
- **Small capitals:** the U is simply the u, which has the right height and weight already. The J is scaled down like K and Z.
- 27 new glyphs: J and U, all their accented forms, IJ, and the small capitals of these. That makes 594 per cut. J is 285 units wide, U 625, in both cuts.
- The switch comes after `smcp` and `c2sc` in the feature file, so that small capitals change too. `salt` includes it.
- **Off by default.** A font of one book should not put a letter on the page that the book cannot have.
- **Checked** by drawing everything again: no other glyph moved, in either cut.

## 21. Open ends

- **More than two cuts.** The amount of rounding and of ink are two numbers, so there could be a cut in between, or a variable font with an ink axis. That would need the same points in both outlines, which they do not have now.
- **Greek.** Half the book. A second font by the same method would be possible.
- **The big capitals** of the title page and the smaller roman of the *Annotationes* are different types and not included.
- **Weakest letters**, where a third copy would help most: Y (7 prints), K and k (8), ver and the parentheses (12 or 13), the colon (19). In the heading fount: Q (3) and X (7). The evidence page has a filter for them.
