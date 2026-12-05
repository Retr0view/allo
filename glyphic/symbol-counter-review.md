# Carved Study symbol review

All **164 encoded punctuation marks and symbols** respond to Counter tension in both the long and short cuts. The inventory includes 52 punctuation marks, 29 currency signs, 9 spacing modifiers, 25 mathematical signs and 49 other symbols.

## Where the dial acts

In **€ £ ? ( )**, the broad curves tighten first. In **¥ # + →**, the visible change occurs where strokes meet or turn. In **– = · …**, the contour of the stroke end or dot carries the adjustment. The dial follows each construction through case-positioned variants, figure substitutions and components such as the two rings and slash in **%**.

**Counter tension (CNTR)** sets the amount. **Counter balance (CBAL)** moves the effect from inward curves and joins at 0, through both at the default of 50, to exterior turns at 100. At a single-sided dot or bar, the available edge carries the effect throughout. Balance is calibrated from movement perpendicular to the outline. At zero tension, turning balance leaves the drawing fixed.

Apparat’s specimen distinguishes tightly drawn counters from gentler outer curves and opens the junctions where strokes meet. In Carved Study, the corresponding choices are firmer bowl corners, shoulders on open forms and short relief at angular joins. Figure spacing, glyph substitutions and the separate Ink traps control stay available in the tester. [Apparat specimen](https://kimeracorp.eu/typefaces/apparat)

## Visibility at specimen size

The raster scan covers all 1,016 drawings with ink in each cut, including components and OpenType alternates. It compares tension 0 and 100 at inner, balanced and outer settings. Text samples use 24 px, weight 400 and Roundness 50. Display samples use 104 px, weight 640 and Roundness 33 with Flare and Chisel at 100.

The percentages below measure the sum of absolute changes in pixel coverage divided by the neutral drawing’s ink coverage, with both drawings aligned to the same pen origin. They show how much of the printed shape changes at full inner tension in the long cut.

| Mark | Previous at 24 px | Revised at 24 px | Previous at 104 px | Revised at 104 px |
|---|---:|---:|---:|---:|
| @ | 0.30% | 12.10% | 0.29% | 10.39% |
| © | 0.83% | 8.49% | 0.82% | 7.98% |
| ® | 0.20% | 8.44% | 0.17% | 7.79% |
| ¶ | 0.04% | 9.16% | 0.08% | 7.97% |
| # | 0.52% | 8.11% | 0.34% | 8.55% |
| ↔ | 0.08% | 7.57% | 0.06% | 8.02% |

Reproduce the full inventory with `python glyphic/scan_counter_visibility.py glyphic/CarvedStudy.ttf glyphic/CarvedStudyShort.ttf > visibility.csv` from the repository root.

## Reading the measurements

For each balance endpoint, the pair of numbers gives the largest point movement over **CNTR 0→50 / 50→100**, in font units (2,048 units per em). The two maxima may occur at different settings. The measurements include control points, whose movement can exceed the change at the printed edge. Contour numbers start at zero and include inherited components.

Both cuts were measured at every combination of weight 100, 400 and 900, Roundness 0 and 100, and optical size 9 and 32. Each was tested with Flare, Chisel and Ink traps at zero and again with all three at 100. Two additional settings cover regular text (400 / 14 / 50 with carving off) and a display setting (640 / 24 / 33 with carving on). Shoulder stayed at 50. Advance widths were checked at all 26 settings per cut.

## Punctuation (52)

| Mark | Code point | Glyph | CBAL 0 | CBAL 100 | Moving contours (in / out) | Shape review |
|---|---|---|---:|---:|---|---|
| ! | U+0021 | `exclam` | 48 / 48 | 48 / 48 | 0,1 / 0,1 | The stem ends and the detached dot respond at their own scale. |
| " | U+0022 | `quotedbl` | 31 / 31 | 31 / 31 | 0,1 / 0,1 | The end corners tighten along the original stroke direction. |
| # | U+0023 | `numbersign` | 65.2 / 65.2 | 45.9 / 53.1 | 0,1 / 0 | Inner balance opens the four-sided central counter. Outer balance shapes the projecting stroke ends. |
| % | U+0025 | `percent` | 36 / 36 | 36 / 36 | 1,2,4 / 0,2,3 | The miniature rings change together. The diagonal inherits the fraction slash’s end treatment. |
| &#x26; | U+0026 | `ampersand` | 19.8 / 29.7 | 24 / 35 | 1,2 / 0 | Inside balance shapes both eyes. Exterior balance shapes the two outer lobes. |
| ' | U+0027 | `quotesingle` | 31 / 31 | 31 / 31 | 0 / 0 | The end corners tighten along the original stroke direction. |
| ( | U+0028 | `parenleft` | 52.2 / 89.5 | 49.4 / 89.7 | 0 / 0 | The long concave and convex sweeps form a matched pair. Their ends and heights hold. |
| ) | U+0029 | `parenright` | 52.2 / 89.5 | 50 / 89.7 | 0 / 0 | The long concave and convex sweeps form a matched pair. Their ends and heights hold. |
| &#x2A; | U+002A | `asterisk` | 43.6 / 43.6 | 9 / 15 | 0 / 0 | The inward turns between the rays and the outer tips share the treatment. |
| , | U+002C | `comma` | 21.1 / 37.2 | 18.1 / 28.6 | 0 / 0 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| - | U+002D | `hyphen` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| . | U+002E | `period` | 39 / 39 | 39 / 39 | 0 / 0 | The edge of each dot tightens. Repeated dots inherit the same treatment. |
| / | U+002F | `slash` | 47 / 47 | 47 / 47 | 0 / 0 | The corners at each end carry tension along the diagonal. |
| : | U+003A | `colon` | 39 / 39 | 39 / 39 | 0,1 / 0,1 | The edge of each dot tightens. Repeated dots inherit the same treatment. |
| ; | U+003B | `semicolon` | 39 / 39 | 39 / 39 | 0,1 / 0,1 | The lower comma hook and upper dot each inherit their own treatment. |
| ? | U+003F | `question` | 41.9 / 72.1 | 20.6 / 30.5 | 0 / 0 | The curved hook responds above the neck. The separate dot stays in position. |
| @ | U+0040 | `at` | 82 / 128 | 67 / 97 | 0,1 / 0 | Inner balance shapes the open spiral channel and the eye of the a. Outer balance shapes the spiral silhouette and the outside of its bowl. |
| &#x5B; | U+005B | `bracketleft` | 29 / 29 | 13 / 13 | 0 / 0 | The two inside elbows and the outside corners of the bracket carry tension. |
| &#x5C; | U+005C | `backslash` | 45 / 45 | 45 / 45 | 0 / 0 | The corners at each end carry tension along the diagonal. |
| &#x5D; | U+005D | `bracketright` | 29 / 29 | 13 / 13 | 0 / 0 | The two inside elbows and the outside corners of the bracket carry tension. |
| &#x5F; | U+005F | `underscore` | 26 / 26 | 26 / 26 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| { | U+007B | `braceleft` | 16.3 / 27.5 | 18 / 29 | 0 / 0 | The paired curves retain the center cusp, straight shaft portions and enclosing direction. |
| } | U+007D | `braceright` | 15.5 / 26 | 17 / 30 | 0 / 0 | The paired curves retain the center cusp, straight shaft portions and enclosing direction. |
| ¡ | U+00A1 | `exclamdown` | 46 / 46 | 46 / 46 | 0,1 / 0,1 | The stem ends and the detached dot respond at their own scale. |
| § | U+00A7 | `section` | 32 / 46.6 | 23.1 / 30.4 | 0,1 / 0 | The two open hooks turn along with the central eye. |
| « | U+00AB | `guillemetleft` | 28.4 / 28.4 | 12.8 / 16 | 0,1 / 0,1 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ¶ | U+00B6 | `paragraph` | 71 / 122 | 71 / 122 | 0 / 0 | The two broad quadrants of the solid bowl tighten together across the balance range. |
| · | U+00B7 | `periodcentered` | 39 / 39 | 39 / 39 | 0 / 0 | The edge of each dot tightens. Repeated dots inherit the same treatment. |
| » | U+00BB | `guillemetright` | 28.4 / 28.4 | 12.8 / 16 | 0,1 / 0,1 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ¿ | U+00BF | `questiondown` | 41.9 / 72.1 | 20.9 / 31.1 | 0 / 0 | The curved hook responds above the neck. The separate dot stays in position. |
| ‐ | U+2010 | `hyphen` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| ‑ | U+2011 | `hyphennobreak` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| ‒ | U+2012 | `figuredash` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| – | U+2013 | `endash` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| — | U+2014 | `emdash` | 28 / 28 | 28 / 28 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| ‘ | U+2018 | `quoteleft` | 21.1 / 36.2 | 17.1 / 25.5 | 0 / 0 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| ’ | U+2019 | `quoteright` | 20.1 / 34.2 | 18.1 / 27.2 | 0 / 0 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| ‚ | U+201A | `quotesinglbase` | 20.1 / 34.2 | 18.1 / 27.2 | 0 / 0 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| “ | U+201C | `quotedblleft` | 21.1 / 36.2 | 17.1 / 25.5 | 0,1 / 0,1 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| ” | U+201D | `quotedblright` | 20.1 / 34.2 | 18.1 / 27.2 | 0,1 / 0,1 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| „ | U+201E | `quotedblbase` | 20.1 / 34.2 | 18.1 / 27.2 | 0,1 / 0,1 | The comma or quotation hook responds. Paired forms inherit the same treatment on each copy. |
| † | U+2020 | `dagger` | 29 / 29 | 4.1 / 7.2 | 0 / 0 | The stroke junctions and the ends of the bar and stem carry tension. |
| ‡ | U+2021 | `daggerdbl` | 29 / 29 | 4.6 / 7.3 | 0 / 0 | The stroke junctions and the ends of the bar and stem carry tension. |
| • | U+2022 | `bullet` | 84 / 84 | 84 / 84 | 0 / 0 | The edge of each dot tightens. Repeated dots inherit the same treatment. |
| … | U+2026 | `ellipsis` | 39 / 39 | 39 / 39 | 0,1,2 / 0,1,2 | The edge of each dot tightens. Repeated dots inherit the same treatment. |
| ‰ | U+2030 | `perthousand` | 36 / 36 | 36 / 36 | 1,2,4,6 / 0,2,3,5 | The miniature rings change together. The diagonal inherits the fraction slash’s end treatment. |
| ′ | U+2032 | `prime` | 34 / 34 | 34 / 34 | 0 / 0 | The end corners tighten along the original stroke direction. |
| ″ | U+2033 | `doubleprime` | 34 / 34 | 34 / 34 | 0,1 / 0,1 | The end corners tighten along the original stroke direction. |
| ‹ | U+2039 | `guilsinglleft` | 28.4 / 28.4 | 12.8 / 16 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| › | U+203A | `guilsinglright` | 28.4 / 28.4 | 12.8 / 16 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ❮ | U+276E | `uni276E` | 28.3 / 28.3 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ❯ | U+276F | `uni276F` | 29 / 29 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |

## Currency (29)

| Mark | Code point | Glyph | CBAL 0 | CBAL 100 | Moving contours (in / out) | Shape review |
|---|---|---|---:|---:|---|---|
| $ | U+0024 | `dollar` | 42.8 / 74.2 | 17.5 / 27.2 | 0,1,2 / 0 | The upper and lower S pockets sit on opposite sides of the stem. Keep its long edges straight. |
| ¢ | U+00A2 | `cent` | 31.3 / 53.3 | 17.5 / 30.1 | 0,1 / 0 | The C-shaped sweep meets a center bar. Its left pocket has a straight stem-side boundary. |
| £ | U+00A3 | `sterling` | 38.2 / 66.3 | 15.7 / 27.7 | 0 / 0 | The broad upper hook carries the change. Keep the crossbar, stem and foot clear. |
| ¤ | U+00A4 | `currency` | 9.2 / 11.3 | 27.5 / 36.8 | 1 / 0 | The ring changes inside or between the four outside projections. Their tips hold. |
| ¥ | U+00A5 | `yen` | 61.7 / 60.4 | 29 / 58 | 0 / 0 | The fork and bar junctions answer the dial. |
| ֏ | U+058F | `uni058F` | 50 / 86 | 28 / 39 | 0 / 0 | The arch carries the change. Its two horizontal bars retain their separation. |
| ؋ | U+060B | `uni060B` | 24 / 41.1 | 19 / 31 | 0,1 / 0 | The upper eye responds. Its separate marks retain their shape and spacing. |
| ৳ | U+09F3 | `uni09F3` | 38 / 64 | 18.3 / 25.7 | 0 / 0 | The curved upper and lower portions respond around the horizontal cross-stroke. |
| ฿ | U+0E3F | `baht` | 16.4 / 22.7 | 23.5 / 29.6 | 1,2 / 0 | Both B-shaped counters or the two exterior lobes respond. Projecting stems and straight ledges hold. |
| ៛ | U+17DB | `uni17DB` | 29 / 50 | 25 / 38 | 1 / 0 | The lower loop can carry tension. Keep the angled crown and crossbar distinct. |
| ₡ | U+20A1 | `coloncurrency` | 52 / 88 | 61 / 93 | 0 / 0 | Apply tension to the C-shaped return while preserving the bar ends. |
| ₦ | U+20A6 | `naira` | 33.1 / 33.1 | 8 / 9 | 0 / 0 | The turns where the currency strokes meet the bars receive a local treatment. |
| ₩ | U+20A9 | `won` | 32.4 / 32.4 | 10.9 / 20 | 0,1,2,3 / 0,1,2 | The turns where the currency strokes meet the bars receive a local treatment. |
| ₪ | U+20AA | `afii57636` | 29 / 29 | 16 / 15 | 0,1 / 0,1 | The interlocking forms carry the treatment at their corners. |
| ₫ | U+20AB | `dong` | 19.8 / 25.5 | 36 / 46 | 1 / 0 | The d-shaped counter or its outer sweep responds. The top stroke and underline hold. |
| € | U+20AC | `euro` | 34.9 / 59 | 20.5 / 32.7 | 0 / 0 | The open upper and lower turns carry the change. The two crossing bars and their endpoints hold. |
| ₭ | U+20AD | `kip` | 63 / 63 | 16.4 / 29 | 0 / 0 | The turns where the currency strokes meet the bars receive a local treatment. |
| ₮ | U+20AE | `tugrik` | 29 / 29 | 6 / 14 | 0 / 0 | The turns where the currency strokes meet the bars receive a local treatment. |
| ₱ | U+20B1 | `peso` | 17 / 29.7 | 22 / 33 | 1 / 0 | The P-shaped counter or its outer bowl responds. The stem ledges and currency bars hold. |
| ₲ | U+20B2 | `guarani` | 52 / 89 | 39.8 / 60.2 | 0 / 0 | The C/G-shaped bowl carries the change. Keep the aperture and G bar clear. |
| ₴ | U+20B4 | `hryvnia` | 31.3 / 53.7 | 18 / 28 | 0,1 / 0,1 | Both horizontal curl shapes respond. Their separating interval stays readable. |
| ₵ | U+20B5 | `cedi` | 52 / 88 | 43 / 68 | 0 / 0 | Apply tension to the C-shaped return while preserving the bar ends. |
| ₸ | U+20B8 | `tenge` | 29 / 29 | 29 / 29 | 0 / 0,1 | The turn at the stem and the separate top bar carry tension. |
| ₹ | U+20B9 | `uni20B9` | 24.9 / 42.8 | 24 / 41 | 0 / 0 | The curved shoulder of the rupee changes. The two bars and diagonal leg stay aligned. |
| ₺ | U+20BA | `uni20BA` | 52.5 / 89.9 | 25 / 38.3 | 0 / 0 | The upturned foot responds on either edge. Preserve the two oblique bars. |
| ₼ | U+20BC | `manat` | 28.4 / 48.6 | 19.1 / 29.3 | 0 / 0 | The arch meets three stems. Keep their straight faces fixed. |
| ₽ | U+20BD | `uni20BD` | 17 / 29.7 | 22 / 33 | 1 / 0 | The P-shaped counter or its outer bowl responds. The stem ledges and currency bars hold. |
| ₾ | U+20BE | `lari` | 52 / 88 | 36 / 56 | 0 / 0 | The broad arch has two intervening currency marks. Keep their projections distinct. |
| ₿ | U+20BF | `bitcoin` | 16.3 / 21 | 23.5 / 29.6 | 1,2 / 0 | Both B-shaped counters or the two exterior lobes respond. Projecting stems and straight ledges hold. |

## Spacing modifiers (9)

| Mark | Code point | Glyph | CBAL 0 | CBAL 100 | Moving contours (in / out) | Shape review |
|---|---|---|---:|---:|---|---|
| ^ | U+005E | `asciicircum` | 60.2 / 50.7 | 37 / 49 | 0 / 0 | The two sides of the accent meet at a short, adjustable apex. |
| &#x60; | U+0060 | `grave` | 49 / 49 | 49 / 49 | 0 / 0 | The small slanted stems carry tension at their ends. |
| ¨ | U+00A8 | `dieresis` | 36 / 36 | 36 / 36 | 0,1 / 0,1 | Both dots inherit the same outline adjustment. |
| ¯ | U+00AF | `macron` | 22 / 22 | 22 / 22 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| ´ | U+00B4 | `acute` | 49 / 49 | 49 / 49 | 0 / 0 | The small slanted stems carry tension at their ends. |
| ¸ | U+00B8 | `cedilla` | 28.3 / 28.3 | 8 / 8 | 0 / 0 | The hook and its terminal carry tension. |
| ˄ | U+02C4 | `arrowheadupmod` | 29 / 29 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ˅ | U+02C5 | `arrowheaddownmod` | 29 / 29 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ˝ | U+02DD | `hungarumlaut` | 46 / 46 | 46 / 46 | 0,1 / 0,1 | The small slanted stems carry tension at their ends. |

## Mathematics (25)

| Mark | Code point | Glyph | CBAL 0 | CBAL 100 | Moving contours (in / out) | Shape review |
|---|---|---|---:|---:|---|---|
| + | U+002B | `plus` | 81 / 64 | 16 / 26 | 0 / 0 | The inward corners around the crossing and the outward stroke ends carry tension. |
| &#x3C; | U+003C | `less` | 61.4 / 61 | 42 / 63 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| = | U+003D | `equal` | 30 / 30 | 30 / 30 | 0,1 / 0,1 | The same end treatment is applied to both bars. |
| &#x3E; | U+003E | `greater` | 61.4 / 61 | 37 / 64 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| &#x7C; | U+007C | `bar` | 36 / 36 | 36 / 36 | 0 / 0 | The vertical stems carry tension at their ends. |
| &#x7E; | U+007E | `asciitilde` | 28 / 28 | 13.7 / 12.2 | 0 / 0 | The crests and troughs carry the treatment along the waves. |
| ¬ | U+00AC | `logicalnot` | 59 / 59 | 59 / 59 | 0 / 0 | The horizontal bar and vertical return carry tension at the elbow and ends. |
| ± | U+00B1 | `plusminus` | 53 / 53 | 14 / 21 | 0 / 0,1 | The inward corners around the crossing and the outward stroke ends carry tension. |
| × | U+00D7 | `multiply` | 96.2 / 70.7 | 39 / 55 | 0 / 0 | The inward corners around the crossing and the outward stroke ends carry tension. |
| ÷ | U+00F7 | `divide` | 39 / 39 | 39 / 39 | 0,1,2 / 0,1,2 | The two dots and the bar carry tension. |
| ⁄ | U+2044 | `fraction` | 36 / 36 | 36 / 36 | 0 / 0 | The corners at each end carry tension along the diagonal. |
| ← | U+2190 | `leftArrow` | 84 / 84 | 65 / 60 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↑ | U+2191 | `upArrow` | 84 / 84 | 62 / 58 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| → | U+2192 | `rightArrow` | 84 / 84 | 65 / 60 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↓ | U+2193 | `downArrow` | 84 / 84 | 62 / 58 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↔ | U+2194 | `leftRightArrow` | 84 / 84 | 67 / 62 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ⇒ | U+21D2 | `rightDoubleArrow` | 84 / 84 | 62 / 59 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ⇔ | U+21D4 | `leftRightDoubleArrow` | 84 / 84 | 62 / 58 | 0,1 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| − | U+2212 | `minus` | 30 / 30 | 30 / 30 | 0 / 0 | The four end corners carry the treatment along a level bar. |
| ∞ | U+221E | `infinity` | 17.2 / 25.3 | 32 / 49 | 1,2 / 0 | Inside balance shapes both eyes. Exterior balance shapes the outside shoulders of each loop. |
| ≈ | U+2248 | `approxequal` | 28 / 28 | 15 / 13.2 | 0,1 / 0,1 | The crests and troughs carry the treatment along the waves. |
| ≠ | U+2260 | `notequal` | 53 / 47 | 21 / 41 | 0 / 0 | The crossing diagonal and horizontal strokes receive a local treatment. |
| ≤ | U+2264 | `lessequal` | 70.3 / 70.3 | 7 / 12 | 0 / 0,1 | The angled stroke and the separate lower bar carry tension. |
| ≥ | U+2265 | `greaterequal` | 70.3 / 70.3 | 7 / 12 | 0 / 0,1 | The angled stroke and the separate lower bar carry tension. |
| ⋯ | U+22EF | `uni22EF` | 39 / 39 | 39 / 39 | 0,1,2 / 0,1,2 | The edge of each dot tightens. Repeated dots inherit the same treatment. |

## Other symbols (49)

| Mark | Code point | Glyph | CBAL 0 | CBAL 100 | Moving contours (in / out) | Shape review |
|---|---|---|---:|---:|---|---|
| ¦ | U+00A6 | `brokenbar` | 33 / 33 | 33 / 33 | 0,1 / 0,1 | The vertical stems carry tension at their ends. |
| © | U+00A9 | `copyright` | 55 / 65 | 43 / 48 | 1,2 / 0,2 | The frame and inset C tighten together. Balance selects the inside or outside curves of each. |
| ® | U+00AE | `registered` | 31 / 37 | 28 / 31 | 1,3 / 0,2 | The frame and inset R tighten together, with a shallower turn in the small bowl. |
| ° | U+00B0 | `degree` | 9.9 / 14.1 | 11 / 15 | 1 / 0 | The inner or outer quarters of the ring respond at the respective endpoint. |
| ℃ | U+2103 | `degreecentigrade` | 68 / 117 | 47.8 / 75.8 | 1,2 / 0,2 | The degree ring and adjacent C both inherit changes from their component glyphs. |
| ℉ | U+2109 | `degreefarenheit` | 29 / 29 | 28 / 28 | 1,2 / 0,2 | The degree ring and adjacent F both inherit the treatment. |
| № | U+2116 | `numero` | 12.8 / 18.6 | 15 / 23 | 2 / 1 | The raised o responds on its inner or outer edges. The N and underline hold. |
| ™ | U+2122 | `trademark` | 63.2 / 63.2 | 8.5 / 14 | 0,1 / 0,1 | The small T and M carry tension through their stroke junctions. |
| ↕ | U+2195 | `upDownArrow` | 84 / 84 | 58 / 54 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↖ | U+2196 | `northWestArrow` | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↗ | U+2197 | `northEastArrow` | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↘ | U+2198 | `southEastArrow` | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↙ | U+2199 | `southWestArrow` | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↩ | U+21A9 | `leftHookArrow` | 34 / 59 | 24 / 36.8 | 0 / 0 | The hooked shaft carries the change. The straight shaft and head hold. |
| ↵ | U+21B5 | `carriagereturn` | 84 / 84 | 65 / 60 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ↺ | U+21BA | `anticlockwiseOpenCircleArrow` | 52 / 88 | 35 / 53 | 0 / 0 | The circular path carries the change. Its arrowhead keeps its direction. |
| ↻ | U+21BB | `clockwiseOpenCircleArrow` | 52 / 88 | 35 / 54 | 0 / 0 | The circular path carries the change. Its arrowhead keeps its direction. |
| ⇐ | U+21D0 | `leftDoubleArrow` | 84 / 84 | 64 / 60 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ⇥ | U+21E5 | `arrowtabright` | 84 / 84 | 65 / 61 | 0 / 0 | Inner balance moves the fork along the shaft. Outer balance draws back the point. The opposing wings stay aligned. |
| ⇧ | U+21E7 | `upWhiteArrow` | 59 / 59 | 23 / 20 | 0,1 / 0,1 | The head and shaft carry the treatment at their turns and ends. |
| ⌃ | U+2303 | `control` | 29.7 / 29.7 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ⌄ | U+2304 | `downArrowHead` | 29 / 29 | 28.3 / 28.3 | 0 / 0 | The inside elbow and outside tip give the chevron two places to carry tension. |
| ⌕ | U+2315 | `uni2315` | 15 / 21.9 | 22.6 / 32.6 | 1 / 0 | The lens responds on either edge while its handle holds. |
| ⌘ | U+2318 | `placeofinterestsign` | 32 / 32 | 22 / 19 | 0,1,2,3,4,5 / 0 | The four loops carry the same treatment around the command symbol. |
| ⌥ | U+2325 | `option` | 29.1 / 29.1 | 5.4 / 10 | 0 / 0,1 | The diagonal and horizontal ends carry tension. |
| ⌦ | U+2326 | `deleteright` | 40 / 40 | 28.3 / 24 | 1,2 / 0,1,2 | The enclosing key shape and inset cross carry tension. |
| ⌫ | U+232B | `deleteleft` | 39.6 / 39.6 | 28.3 / 24 | 1,2 / 0,1,2 | The enclosing key shape and inset cross carry tension. |
| ⎋ | U+238B | `brokenCircleNorthWestArrow` | 64 / 64 | 39.5 / 37.3 | 0,1 / 0,1 | The circular path and angled arrow receive the treatment. |
| ⏎ | U+23CE | `returnsymbol` | 84 / 84 | 65 / 60 | 0 / 0 | The inner junctions and external turns of the arrow carry tension. |
| ␣ | U+2423 | `spaceopenbox` | 27 / 27 | 13 / 13 | 0 / 0 | The open box carries tension in its two elbows and exterior corners. |
| ■ | U+25A0 | `blackSquare` | 43 / 43 | 43 / 43 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| □ | U+25A1 | `whiteSquare` | 29 / 29 | 16 / 14 | 1 / 0,1 | Corners carry the treatment around the geometric outline. |
| ▲ | U+25B2 | `triagup` | 84 / 84 | 84 / 84 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ▴ | U+25B4 | `uni25B4` | 53 / 53 | 53 / 53 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ▶ | U+25B6 | `triagrt` | 84 / 84 | 84 / 84 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ▸ | U+25B8 | `uni25B8` | 53 / 53 | 53 / 53 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ▼ | U+25BC | `triagdn` | 84 / 84 | 84 / 84 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ▾ | U+25BE | `uni25BE` | 53 / 53 | 53 / 53 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ◀ | U+25C0 | `blackleftpointingtriangle` | 84 / 84 | 84 / 84 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ◂ | U+25C2 | `uni25C2` | 53 / 53 | 53 / 53 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ◆ | U+25C6 | `diamondblack` | 33 / 33 | 33 / 33 | 0 / 0 | Corners carry the treatment around the geometric outline. |
| ○ | U+25CB | `uni25CB` | 84 / 84 | 65 / 60 | 1 / 0 | Balance moves tension between the two circles forming the ring. |
| ● | U+25CF | `circleblack` | 84 / 84 | 84 / 84 | 0 / 0 | The solid disk carries tension in its curved outline. |
| ★ | U+2605 | `blackstar` | 29.2 / 29.2 | 10.7 / 15 | 0 / 0 | The inner angles between the rays and the star’s tips carry tension. |
| ♥ | U+2665 | `heartBlackSuit` | 52.5 / 89.4 | 39.1 / 61.6 | 0 / 0 | Inner balance shapes the curves facing the cleft. Outer balance shapes the lobes descending toward the tip. |
| ⚠ | U+26A0 | `warningSign` | 31.1 / 31.1 | 43 / 39 | 1,2 / 0 | The triangular boundary and central exclamation respond. |
| ✓ | U+2713 | `dngb_check` | 29 / 29 | 29 / 29 | 0 / 0 | Interior junctions and exterior stroke ends carry tension. |
| ✕ | U+2715 | `uni2715` | 29 / 29 | 12 / 22 | 0 / 0 | Interior junctions and exterior stroke ends carry tension. |
| ✗ | U+2717 | `dngb_ballotx` | 29.7 / 29.7 | 13.5 / 13.5 | 0 / 0 | Interior junctions and exterior stroke ends carry tension. |

## Alternates and construction glyphs

These 78 additional drawings include case forms, stylistic alternates, spacing-accent parts and the component shared by percent and per mille. The last three are additional private-use construction outlines.

| Glyph | Private mapping | CBAL 0 | CBAL 100 | Moving contours (in / out) | Role |
|---|---|---:|---:|---|---|
| `dollar.ss04` | — | 52.8 / 92 | 23.6 / 36.1 | 0 / 0 | Open S variant with short currency bars. |
| `cent.ss04` | — | 40 / 69 | 27.5 / 40.2 | 0 / 0 | Open C variant with short currency bars. |
| `parenleft.case` | U+E081 | 52.2 / 89.5 | 49.4 / 89.7 | 0 / 0 | Case-positioned form. |
| `parenright.case` | U+E082 | 52.2 / 89.5 | 50 / 89.7 | 0 / 0 | Case-positioned form. |
| `bracketleft.case` | U+E083 | 29 / 29 | 13 / 13 | 0 / 0 | Case-positioned form. |
| `bracketright.case` | U+E084 | 29 / 29 | 13 / 13 | 0 / 0 | Case-positioned form. |
| `braceleft.case` | U+E085 | 16.3 / 27.5 | 18 / 29 | 0 / 0 | Case-positioned form. |
| `braceright.case` | U+E086 | 15.5 / 26 | 17 / 30 | 0 / 0 | Case-positioned form. |
| `at.case` | U+E087 | 82 / 128 | 67 / 97 | 0,1 / 0 | Raised @ inherits the same spiral and eye treatment. |
| `hyphen.case` | U+E088 | 28 / 28 | 28 / 28 | 0 / 0 | Case-positioned form. |
| `hyphennobreak.case` | — | 28 / 28 | 28 / 28 | 0 / 0 | Case-positioned form. |
| `endash.case` | U+E089 | 28 / 28 | 28 / 28 | 0 / 0 | Case-positioned form. |
| `figuredash.case` | U+E08A | 28 / 28 | 28 / 28 | 0 / 0 | Case-positioned form. |
| `emdash.case` | U+E08B | 28 / 28 | 28 / 28 | 0 / 0 | Case-positioned form. |
| `bullet.case` | U+E08C | 84 / 84 | 84 / 84 | 0 / 0 | Case-positioned form. |
| `colon.case` | U+E092 | 39 / 39 | 39 / 39 | 0,1 / 0,1 | Case-positioned form. |
| `less.case` | U+E097 | 61.4 / 61 | 42 / 63 | 0 / 0 | Case-positioned form. |
| `greater.case` | U+E098 | 61.4 / 61 | 37 / 64 | 0 / 0 | Case-positioned form. |
| `lessequal.case` | U+E099 | 70.3 / 70.3 | 7 / 12 | 0 / 0,1 | Case-positioned form. |
| `greaterequal.case` | U+E09A | 70.3 / 70.3 | 7 / 12 | 0 / 0,1 | Case-positioned form. |
| `equal.case` | U+E09B | 30 / 30 | 30 / 30 | 0,1 / 0,1 | Case-positioned form. |
| `notequal.case` | U+E09C | 53 / 47 | 21 / 41 | 0 / 0 | Case-positioned form. |
| `plus.case` | U+E09D | 81 / 64 | 16 / 26 | 0 / 0 | Case-positioned form. |
| `minus.case` | U+E09E | 30 / 30 | 30 / 30 | 0 / 0 | Case-positioned form. |
| `multiply.case` | U+E09F | 96.2 / 70.7 | 39 / 55 | 0 / 0 | Case-positioned form. |
| `divide.case` | U+E0A0 | 39 / 39 | 39 / 39 | 0,1,2 / 0,1,2 | Case-positioned form. |
| `plusminus.case` | U+E0A1 | 53 / 53 | 14 / 21 | 0 / 0,1 | Case-positioned form. |
| `approxequal.case` | U+E0A2 | 28 / 28 | 15 / 13.2 | 0,1 / 0,1 | Case-positioned form. |
| `asciitilde.case` | U+E0A3 | 28 / 28 | 13.7 / 12.2 | 0 / 0 | Case-positioned form. |
| `asterisk.case` | U+E0A4 | 55.1 / 55.1 | 12 / 23 | 0 / 0 | Case-positioned form. |
| `infinity.case` | — | 17.2 / 25.3 | 32 / 49 | 1,2 / 0 | Case-positioned form. |
| `_zero_percent` | — | 10.6 / 15.6 | 12 / 17 | 1 / 0 | Miniature ring shared by % and ‰. |
| `leftArrow.case` | U+E1D2 | 84 / 84 | 65 / 60 | 0 / 0 | Case-positioned form. |
| `leftDoubleArrow.case` | U+E1D5 | 84 / 84 | 64 / 60 | 0 / 0 | Case-positioned form. |
| `rightArrow.case` | U+E1D7 | 84 / 84 | 65 / 60 | 0 / 0 | Case-positioned form. |
| `rightDoubleArrow.case` | U+E1DA | 84 / 84 | 62 / 59 | 0 / 0 | Case-positioned form. |
| `leftRightArrow.case` | U+E1DC | 84 / 84 | 67 / 62 | 0 / 0 | Case-positioned form. |
| `leftRightDoubleArrow.case` | U+E1DE | 84 / 84 | 62 / 58 | 0,1 / 0 | Case-positioned form. |
| `northEastArrow.case` | — | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Case-positioned form. |
| `southEastArrow.case` | — | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Case-positioned form. |
| `southWestArrow.case` | — | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Case-positioned form. |
| `northWestArrow.case` | — | 84.9 / 84.9 | 60.8 / 56.6 | 0 / 0 | Case-positioned form. |
| `exclamdown.case` | U+E1E1 | 46 / 46 | 46 / 46 | 0,1 / 0,1 | Case-positioned form. |
| `questiondown.case` | — | 41.9 / 72.1 | 20.9 / 31.1 | 0 / 0 | Case-positioned form. |
| `bullet.case.ss05` | — | 59 / 59 | 59 / 59 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `bullet.ss05` | — | 59 / 59 | 59 / 59 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `colon.case.ss05` | — | 27 / 27 | 27 / 27 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `colon.ss05` | — | 27 / 27 | 27 / 27 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `comma.ss05` | — | 22.1 / 36.2 | 11.2 / 17.5 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `dieresis.ss05` | — | 25 / 25 | 25 / 25 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `divide.case.ss05` | — | 29 / 29 | 29 / 29 | 0,1,2 / 0,1,2 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `divide.ss05` | — | 29 / 29 | 29 / 29 | 0,1,2 / 0,1,2 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `ellipsis.ss05` | — | 27 / 27 | 27 / 27 | 0,1,2 / 0,1,2 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `exclam.ss05` | — | 36 / 36 | 36 / 36 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `exclamdown.case.ss05` | — | 36 / 36 | 36 / 36 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `exclamdown.ss05` | — | 36 / 36 | 36 / 36 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `period.ss05` | — | 27 / 27 | 27 / 27 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `periodcentered.ss05` | — | 27 / 27 | 27 / 27 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `question.ss05` | — | 41.9 / 72.1 | 20.6 / 30.5 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `questiondown.case.ss05` | — | 41.9 / 72.1 | 20.9 / 31.1 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `questiondown.ss05` | — | 41.9 / 72.1 | 20.9 / 31.1 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quotedblbase.ss05` | — | 21.1 / 33.2 | 11.2 / 17.3 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quotedblleft.ss05` | — | 21.1 / 34.2 | 11.2 / 15.3 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quotedblright.ss05` | — | 21.1 / 33.2 | 11.2 / 17.3 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quoteleft.ss05` | — | 21.1 / 34.2 | 11.2 / 15.3 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quoteright.ss05` | — | 21.1 / 33.2 | 11.2 / 17.3 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `quotesinglbase.ss05` | — | 21.1 / 33.2 | 11.2 / 17.3 | 0 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `semicolon.ss05` | — | 27 / 36.2 | 27 / 27 | 0,1 / 0,1 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `uni060B.ss05` | — | 24 / 41.1 | 19 / 31 | 0,1 / 0 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `uni22EF.ss05` | — | 27 / 27 | 27 / 27 | 0,1,2 / 0,1,2 | Alternate dot or punctuation detail. The response is measured on its complete drawing. |
| `grave.spacingPart` | — | 49 / 49 | 49 / 49 | 0 / 0 | Spacing accent component. |
| `dieresis.spacingPart` | — | 36 / 36 | 36 / 36 | 0,1 / 0,1 | Spacing accent component. |
| `macron.spacingPart` | — | 22 / 22 | 22 / 22 | 0 / 0 | Spacing accent component. |
| `acute.spacingPart` | — | 49 / 49 | 49 / 49 | 0 / 0 | Spacing accent component. |
| `cedilla.spacingPart` | — | 28.3 / 28.3 | 8 / 8 | 0 / 0 | Spacing accent component. |
| `largerighthook` | U+E10F | 43.7 / 74.6 | 29.5 / 42.2 | 0 / 0 | Private-use hook drawing. |
| `crossbar` | U+EED6 | 20 / 20 | 20 / 20 | 0 / 0 | Barred letter construction stroke. |
| `commaaccent` | U+F6C3 | 15.7 / 15.7 | 8.5 / 8.2 | 0 / 0 | Comma accent component. |
