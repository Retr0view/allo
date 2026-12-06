# Carved Study

An experimental upright cut of Allo with adjustable terminals and ink traps, inspired by the carved lettering in [Faculty Glyphic](https://github.com/DylanYoungKoto/FacultyGlyphic). The carved drawing is based on Allo.

![Ensor with neutral stems, short curved flares, and long curved flares](glyphic/comparison.png)

Download [CarvedStudy.ttf](glyphic/CarvedStudy.ttf), or open [the editable specimen](glyphic/specimen.html) from a local checkout. Open the HTML from the checkout so its fonts and bundled controls resolve locally. The specimen opens on “Ensor” with Flare and Chisel at 100 and Ink traps at 0. Use Flare length to move continuously between the short and long profiles.

| Axis | Range | Effect |
|---|---|---|
| Terminal flare (`FLAR`) | 0–100 | Curves the sides of stems into level feet and flares the arms of E |
| Flare length (`FLEN`) | 0–100 | Extends the curve along the stem from the former short cut to the former long cut |
| Contrast (`CTST`) | 0–100 | Adds contrast and bracketed terminals, then switches to the serif drawing near the top of the dial |
| Exposure (`EXPO`) | −100–100 | Spreads ink at negative settings and thins the outlines to hairlines and clears all ink at +100, with fixed advances |
| Viscosity (`VISC`) | 0–100 | Pools ink inside open joins and rounds enclosed counters as Exposure approaches −100 |
| Chisel cut (`CHSL`) | 0–100 | Carves asymmetric upper entries and shapes the terminals of E and r |
| Counter tension (`CNTR`) | 0–100 | Shapes bowls and open curves, relieves angular joins, and firms up the corners of marks and symbols |
| Counter balance (`CBAL`) | 0–100 | Routes Counter tension from the inner curves at 0 to the outer curves at 100, with an equal mix at 50 |
| Shoulder relief (`SHLD`) | 0–100 | Shapes active ink wells in n, m and r |
| Ink traps (`TRAP`) | 0–100 | Opens rounded wells at crowded joins, including the bowl of @, the waists of B and 8, and lowercase shoulders |

Choose **Editorial** to try “Histogram”. At Exposure 0, Contrast 90 introduces the serif drawing and the brackets fill out through 100. Try Weight 400 and Contrast 100 to compare with the neutral Exposure reference. The endpoint uses Source Serif 4 outlines fitted to Carved Study’s advances, with a rounder upper terminal on G. Where a character has no matching serif outline, Carved Study uses its existing Contrast drawing. Both downloads include the native endpoint. [Source Serif 4](https://github.com/adobe-fonts/source-serif) · [OFL license](glyphic/roman/OFL.txt)

Counter balance starts at 50 in both fonts and the tester, sharing tension between the inner and outer edges. Turn it to 0 for the inside or 100 for the outside. Five calibrated positions keep the curve treatment at a comparable strength through the sweep. A solid mark with a single usable edge carries its treatment through the whole range. At hairline weights, a join also keeps one treatment when moving the other edge by a single font unit would overpower it. At zero tension, moving Balance leaves the drawing still. Counter tension and Shoulder relief default to 50. Set either to 0 for the previous design or to 100 for the strongest treatment. Shoulder relief takes effect when Ink traps is above zero. Flare, Chisel and Ink traps default to zero. Both fonts also retain Allo’s Weight (100–900), Roundness (0–100), and Optical Size (9–32) axes. The comparison above uses weight 400, roundness 0, and optical size 14. The controls affect exposed horizontal terminals on straight vertical stems, including those in H, I, l and n. Roundness softens the carved terminals. S and s keep their original terminals throughout the Chisel range. Accented composites inherit their base letters’ changes. Select **Numbers** or **Symbols** in the tester to inspect individual stroke endings. Flare broadens each exposed cap across its stroke, and Chisel draws one corner inward on exposed tips. It clips the baseline corner on 1, 4 and 7, and uses shallow, symmetric cuts on arithmetic operators. Operator Flare runs at one-third strength to keep the bars straight. The dollar sign is carved at the projecting stem tips, and the crossbars of € and ¥ use a quieter treatment. Parentheses, brackets and braces have mirrored cuts. The four cardinal arrows carry a small flare and bevel at the tail. Flare and Chisel preserve closed bowls.

Counter tension pulls the sides of round bowls straighter before their corners turn. It tightens the undersides of shoulders in n and r, both bends of s, and both eyes of 8. In @, the open spiral and the enclosed a each tighten at their own stroke width. The inside of © and ® carries the treatment on the frame and the inset letter together. On angular letters, figures and operators, it shapes the pockets where strokes meet. In arrows, it shapes the fork or the outside tip while keeping the shaft straight. On isolated dots and bars the corners carry the change. Accented letters, ligatures, fractions and figure variants inherit the treatment from their components or use their own contours. Tabular figures retain their equal advances. See the [symbol-by-symbol review](glyphic/symbol-counter-review.md) for individual signs.

Viscosity starts at 0. For a display proof, set `font-variation-settings: "EXPO" -100, "VISC" 70` and compare **hush H8o** at Viscosity 0 and 100. Look under the h shoulder, at the ends of the H crossbar, and inside the bowls of 8. The effect begins near Exposure −35 and reaches full strength at −100. Choose **Contact** for a pair proof. Viscosity changes the ink between neighbors at fixed glyph positions. The Spacing dial controls tracking independently, and ordinary kerning still sets each pair’s starting distance.

At normal tracking, Viscosity can bridge a small gap before neighboring strokes overlap. In **Ensor**, separate curves follow the arms of E, the two lobes of s and the side of o facing r. Try Exposure −85 and sweep Viscosity on `Ensor` and `●•●`. The shape of the approaching neck is inspired by the [Gooey demo](https://libraries.dev/gooey). These are native quadratic outlines in the downloadable fonts. Compare the geometry alone using `font-feature-settings: "rclt" 0` at the same Exposure and Viscosity. The tester uses one SVG filter on the editable text for contact at any tracking. It blends nearby strokes after kerning and letter spacing are applied, then sharpens the shared edge and restores the original ink. The filter responds to Size, dark Exposure and Viscosity.

The [type tester](glyphic/specimen.html#try) supports Carved Study and original Allo. The Flare length dial starts at 100. At 0 it uses the short profile, and at 50 the flare reaches halfway between the two profiles. The older short-font download also includes the full axis and opens at 0. Exposure starts at 0, preserving the original drawing. At dark settings, horizontal bars blend into stems through rounded inside corners. Toward +80, crossbars thin faster than upright strokes. Final hairlines hold their span until the outlines clear at +100 in the same advance cells. Flare length and Exposure work directly in the downloadable fonts, for example with `font-variation-settings: "FLAR" 100, "FLEN" 50, "EXPO" 30`. Choose **Counters** to compare words, figures, Cyrillic and compound symbols such as @, © and §. The inner/outer contrast is inspired by the [Apparat specimen](https://kimeracorp.eu/typefaces/apparat). Choose **Joins** to inspect the notches. In @ the lower bowl-to-upright join opens more deeply than the upper one. The waist of 8 opens from both sides. Compare it with the waist of 3, the shoulder of 5 and the elbow under the top bar of 7. The Joins sample also includes g, æ and ß alongside the currency joins in $, €, ₹ and ₿. The tabular figures and raised @ inherit their base drawings. The lowercase n and m open more along the shoulder than along the stem, and r has a shallow well beneath its shoulder entry. The wells deepen in heavier weights. Roundness reshapes each active well from narrow and deep at 0 to wider and shallower at 100. At 50 the dial uses the original rounded-bottom well. Optical sizing follows the text size automatically. Clear **Auto optical size** to reveal the manual Optical size dial (9–32, initially 14). Choose **Clock** and switch between proportional and tabular figures to compare times and prices. Drag a dial vertically or focus it and use the arrow keys. The interaction code uses UI SDK. To rebuild its browser bundle, run `npm ci` and `npm run build` inside `glyphic/tester`.

The negative Exposure range is calibrated against the upright “Exposure” sample in the [205TF specimen, pp. 5–8](https://back.205.tf/data/pdf-72a6e9a3405ad2654a0c8021a3587ac2.pdf#page=5). At regular weight and optical size 14, −50 gives roughly twice the neutral ink and −100 gives about three times the neutral ink. The eye of e closes at −100, while 8 retains about 22% of its lower counter area and 16% of its upper counter area. Accents and fraction parts gain clearance as their strokes spread. Heavier weights start with smaller counters and reach solid joins sooner. For the upper bowl returns in g, q, and single-storey a, Roundness eases the ink well as the two sides approach one another.

For a visible comparison, select **Counters**, set **Counter tension** to 100 and sweep **Counter balance**. Watch how the two eyes of 8 trade emphasis with its outer lobes, then compare the angled joins of M, 4 and the arrows. The dial acts on the drawing selected by OpenType, so figure spacing and ligature choices stay independent.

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
