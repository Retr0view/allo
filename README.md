# Carved Study

An experimental upright cut of Allo with adjustable terminals and ink traps, inspired by the carved lettering in [Faculty Glyphic](https://github.com/DylanYoungKoto/FacultyGlyphic). All outlines come from Allo.

![Ensor with neutral stems, short curved flares, and long curved flares](glyphic/comparison.png)

Download [CarvedStudy.ttf](glyphic/CarvedStudy.ttf), or open [the editable specimen](glyphic/specimen.html) from a local checkout. Open the HTML from the checkout so its fonts and bundled controls resolve locally. The specimen opens on “Ensor” with Flare and Chisel at 100 and Ink traps at 0. Its short and long profiles share terminal widths and slider settings.

| Axis | Range | Effect |
|---|---|---|
| Terminal flare (`FLAR`) | 0–100 | Curves the sides of stems into level feet and flares the arms of E |
| Chisel cut (`CHSL`) | 0–100 | Carves asymmetric upper entries and shapes the terminals of E and r |
| Counter tension (`CNTR`) | 0–100 | Tightens selected bowls, arches and open curves in letters, figures and symbols while preserving advances |
| Counter balance (`CBAL`) | 0–100 | Routes Counter tension from the inner curves at 0 to the outer curves at 100, with an equal mix at 50 |
| Shoulder relief (`SHLD`) | 0–100 | Shapes active ink wells in n, m and r |
| Ink traps (`TRAP`) | 0–100 | Opens tapered, round-bottomed wells at tight joins in M, N, W, k, m and n |

Counter balance defaults to 0. With Counter tension above zero, turn Balance to 50 to apply half of each treatment, or to 100 for the outer curve alone. At zero tension, moving Balance leaves the drawing still. Counter tension and Shoulder relief default to 50. Set either to 0 for the previous design or to 100 for the strongest treatment. Shoulder relief takes effect when Ink traps is above zero. Flare, Chisel and Ink traps default to zero. Both fonts also retain Allo’s Weight (100–900), Roundness (0–100), and Optical Size (9–32) axes. The comparison above uses weight 400, roundness 0, and optical size 14. The controls affect exposed horizontal terminals on straight vertical stems, including those in H, I, l and n. Roundness softens the carved terminals. S and s keep their original terminals throughout the Chisel range. Accented composites inherit their base letters’ changes. Select **Numbers** or **Symbols** in the tester to inspect individual stroke endings. Flare broadens each exposed cap across its stroke, and Chisel draws one corner inward on exposed tips. It clips the baseline corner on 1, 4 and 7, and uses shallow, symmetric cuts on arithmetic operators. Operator Flare runs at one-third strength to keep the bars straight. The dollar sign is carved at the projecting stem tips, and the crossbars of € and ¥ use a quieter treatment. Parentheses, brackets and braces have mirrored cuts. The four cardinal arrows carry a small flare and bevel at the tail. Flare and Chisel preserve closed bowls. Counter tension is strongest in O, o and 0. It also shapes the bowls in b, d, p, q and g, the curved sides of B, D, P and R, and the eye of e. In capitals it shapes the open curves of C, G, J, S and U, and the bowl of Q around its tail. The same dial shapes the underside of r, the arches in n, m and h, the turn in u, the openings in c and e, and both inner bends of s. In the numerals it shapes 0, 2, 3, 5, 6, 8 and 9. The lower counter of 8 takes a slightly stronger cut than the upper one at regular and heavy weights. Both use a gentler setting at the hairline. Hooks, Cyrillic bowls, related ligatures, currency signs and curved punctuation receive a lighter treatment. The build looks for sustained turns in the sharp source outlines, keeping accents, the faces of terminals and straight constructions independent. Straight edges, terminal faces and currency bars keep their original positions. See the [symbol-by-symbol review](glyphic/symbol-counter-review.md) for coverage. Tabular figures retain their equal advances.

The [type tester](glyphic/specimen.html#try) supports both Carved Study profiles and original Allo. Both Carved Study profiles have dials for Weight, Roundness, Flare, Chisel, Ink traps, Shoulder relief, Counter tension, Counter balance, Size, Line height, and Spacing. Choose **Counters** to compare words, capitals, Cyrillic and figures. The inner/outer contrast is inspired by the [Apparat specimen](https://kimeracorp.eu/typefaces/apparat). Choose **Joins** to inspect the notches. The lowercase n and m open more along the shoulder than along the stem, and r has a shallow well beneath its shoulder entry. The wells deepen in heavier weights. Roundness reshapes each active well from narrow and deep at 0 to wider and shallower at 100. At 50 the dial uses the original rounded-bottom well. Optical sizing follows the text size automatically. Clear **Auto optical size** to reveal the manual Optical size dial (9–32, initially 14). Choose **Clock** and switch between proportional and tabular figures to compare times and prices. Drag a dial vertically or focus it and use the arrow keys. The interaction code uses UI SDK. To rebuild its browser bundle, run `npm ci` and `npm run build` inside `glyphic/tester`.

Counter tension reaches 192 directly tuned outlines and 424 encoded characters through component reuse. The symbol review covers all 164 encoded punctuation marks and symbols. For a visible comparison, select **Counters**, set **Counter tension** to 100 and move **Counter balance** between 0, 50 and 100. Watch the two loops of 8 or the space under the shoulder of n.

Pair kerning is sampled at 108 combinations of optical size, weight, roundness, flare and chisel. The build compares ordered pairs of visible, advancing glyphs, including ligatures and alternates. It adds clearance where carving crowds a pair and tightens the open sides of the lowercase s in ns and so. Combining marks use the existing attachment lookups. The Spacing dial adds tracking on top of the font’s kerning.

To rebuild the fonts, install FreeType and the Python dependencies with `python -m pip install -r glyphic/requirements.txt`, then run `python glyphic/build.py`. The original Allo family and build instructions follow.

# Allo

Allo is your friendly neighborhood typeface. It’s variable in weight and roundness, with proportions and curves
designed to feel warm without being too cute and clear without being too cold. It’s a perfect companion out of the
box, and three variable axes and plenty of alternates let you tune its personality to exactly what you need.

Allo is optimized for screens and interfaces, with an optical size that adjusts automatically between text and
display. And it’s packed with big little details: tabular figures, fractions, punctuation that lifts beside capitals,
arrows that appear when you type them, a host of alternates and symbols, as well as a true oblique in every weight.

### [Type specimen at allo.joshpuckett.me →](https://allo.joshpuckett.me)

<br>

![Allo: the typeface, and its character set](documentation/readme-row1.png)
![Allo: OpenType features, and interface icons and symbols](documentation/readme-row2.png)

## Download

Get `Allo-1.2.3.zip` from the [latest release](https://github.com/joshpuckett/allo/releases/latest):

| Folder | Contents |
|---|---|
| `fonts/otf` | 18 static fonts, Thin to Black, each with an Oblique |
| `fonts/variable` | `AlloVariable.ttf`: all optical sizes, weights and roundnesses |
| `fonts/webfonts` | The same fonts as WOFF2, plus `AlloVariableFriendly.woff2` (roundness fixed at 50, about half the size) |

The static and variable fonts are separate families, **Allo** and **Allo Variable**, so both can be installed.

## Web

From npm:

```sh
npm install allo-font
```

```js
import "allo-font";            // the full variable font, and the obliques
// import "allo-font/friendly"; // or: roundness fixed at 50, about half the size
```

```css
body {
  font-family: "Allo", system-ui, sans-serif;
}
```

Or host the files yourself, from `fonts/webfonts`:

```css
@font-face {
  font-family: "Allo";
  src: url("AlloVariable.woff2") format("woff2");
  font-weight: 100 900;
  font-style: normal;
  font-display: swap;
}

body {
  font-family: "Allo", system-ui, sans-serif;
}
```

- **Optical size** follows the font size (`font-optical-sizing: auto`, the CSS default). Set it to `none` to keep the
  Text design at every size, or pick one with `font-variation-settings: "opsz" 32`.
- **Roundness** has no CSS property: use `font-variation-settings: "ROND" 0` (sharp) to `"ROND" 100` (round).
  Default 50.
- **Smaller file:** `AlloVariableFriendly.woff2` has roundness fixed at 50; `"ROND"` has no effect. Its family name
  is "Allo Variable Friendly".
- **Obliques:** the npm CSS includes them. Self-hosting, add an `@font-face` with `font-style: italic` and the matching `font-weight` for each oblique WOFF2
  you use (`Allo-Oblique.woff2`, `Allo-BoldOblique.woff2`, …).

## Axes

| Axis | Tag | Range | Default | Named values |
|---|---|---|---|---|
| Optical size | `opsz` | 9–32 | 14 | 9 Small, 14 Text, 32 Display |
| Weight | `wght` | 100–900 | 400 | Thin 100 to Black 900 |
| Roundness | `ROND` | 0–100 | 50 | 0 Sharp, 50 Friendly, 100 Round |

Display (32) is tighter, with stronger optical corrections. Below 14 only the spacing changes. The static fonts are
the variable font at opsz 14, ROND 50.

## OpenType features

| Feature | Effect |
|---|---|
| `ss01` Single-story a | ɑ-shaped a |
| `ss02` Disambiguation | Serifed I, tailed l, footed 1, slashed zero |
| `ss03` Open figures | Open 4, 6 and 9 |
| `ss04` Broken-bar currency | $ and ¢ with the stroke only above and below |
| `ss05` Round dots | Dots and comma heads stay round at every roundness |
| `cv01`–`cv04` | Footed 1, slashed zero, tailed l, serifed I, separately |
| `cv05` | Dotted zero |
| `tnum` | Tabular figures |
| `zero` | Slashed zero |
| `frac` | Fractions: 1/2 → ½ |
| `sups`, `subs`, `numr`, `dnom` | Superscript, subscript, numerator, denominator |
| `case` | Punctuation and symbols raised for capitals |
| `liga` | tt, ff, tf, ft with a shared crossbar |
| `clig` | Typed arrows: `->` → →, `=>` → ⇒, `<->` → ↔, with a space or nothing either side |
| `calt` | Brackets, signs, ¿ and ¡ raised beside capitals and figures |
| `locl` | Bulgarian Cyrillic forms (`lang="bg"`), and the Serbian and Macedonian б (`sr`, `mk`) |

`clig` and `calt` are on by default. `font-feature-settings: "clig" 0` turns off only the typed arrows (for code, say),
`"calt" 0` only the raised brackets and signs. Browsers turn ligatures off when letter-spacing is set.

## Build

Python 3.9 or newer:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

Writes `fonts/` (variable TTF and WOFF2; 18 static OTFs and WOFF2s, autohinted with AFDKO), `fonts/SHA256SUMS` and
`Allo-1.2.3.zip`. Dependencies are pinned and `release.json` fixes the timestamp, so builds are reproducible.

## Sources

`sources/Allo.designspace` (designspace 5, UFO) has 48 masters: opsz 9, 14, 20, 32 × wght 100, 400, 580, 900 ×
ROND 0, 50, 100, plus eight sparse layers at ROND 10 and 30 for heavy joins. The opsz 9 masters are the opsz 14
masters with wider spacing (`release.json` "smallShift"). Corners are rounded in the outlines; the build compiles
the sources as they are. Keep points compatible across masters.

`sources/static` holds the 18 static fonts' sources: cut from the variable masters at opsz 14, ROND 50, then edited
separately. The obliques are separate drawings, not a slant axis.

## Contributing

Found a problem, or missing a character? Please [open an issue](https://github.com/joshpuckett/allo/issues); a
screenshot and the text you typed help a lot.

Pull requests that change the masters or the font files aren't accepted for now. Every change to a letter gets
reviewed by eye across all the weights and axes, and that's hard to do well for work that arrives from outside. If
you have a larger idea, such as a new script, open an issue first so we can talk about it.

You're free to modify Allo and ship your own version under the [license](OFL.txt).

## License

[SIL Open Font License 1.1](OFL.txt): free to use, modify and redistribute, including commercially. The fonts can't
be sold by themselves.

## Credit

Allo began from [Inter](https://github.com/rsms/inter) 4.2, which provided an incredible base to work from. Every
one of Allo's glyphs has been redrawn, with extensive work on spacing, kerning, features and axes, all tuned for the
friendly character that makes Allo its own. I owe a huge debt of gratitude to my friend [Rasmus Andersson](https://rsms.me) for creating
Inter and releasing it under an open license; without it, Allo would not exist.

Allo also pays homage to Honk Sans by [Seb McLauchlan](https://www.sebmclauchlan.com) and aims to bring some of that
same warmth and fun to everyone.
