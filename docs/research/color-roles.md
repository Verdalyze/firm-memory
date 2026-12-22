# Dark blue behind Terminal EBITDA Multiple

Exploratory study, 22 December 2026. The reviewer objected to the repeated navy strips in the [Moelis grid comparison](grid-role-check.md). The original has a navy main section banner (#1E2746), medium blue panel titles (#5A83AF) and pale blue axis strips (#E2E6F2). The generated deck had learned a plausible primary (#1E2747) but reused it behind all six axis labels. A nearly correct palette produced a visible mismatch.

## Public reactions and controls

The [recent comments and design instructions](colour-voice.md) suggest recurring combinations to challenge in review. Additional queries included “navy AI slop websites design teal accent colors 2026” and “2026 generative website bias color palette”. I retained direct discussions and a large observational counterexample, excluding vendor popularity claims.

- A [Hacker News discussion](https://news.ycombinator.com/item?id=49290499) flags navy combined with gradients, heavy outlines and other technology motifs. The owner's warning concerns a solid, repeated strip. The distinction matters.
- [Frontend developers](https://www.reddit.com/r/Frontend/comments/1ret0ol/why_are_websites_starting_to_look_like_this/) associate blue-purple gradients on dark themes with automated work. Others report similar human-designed sites. The [HTTP Archive](https://almanac.httparchive.org/en/2025/generative-ai) points to Tailwind adoption as a competing explanation for widespread indigo.
- A [May 2026 design thread](https://www.reddit.com/r/webdesign/comments/1te1sui/whatever_this_is_called_i_hate_it/) reports warm brown and orange alongside mixed italics. Replacing the old default with a fashionable color combination can repeat the problem.

These are cues to review. They cannot authenticate a file or establish banker consensus.

## Same label, seven original exhibits

I selected every archived Q page whose spec includes a main grid panel. For each of the seven DCF pages I manually located the horizontal variable label on the original page image and took the modal RGB triplet in a sample of its background. Approximate values reflect JPEG encoding. White can indicate an unfilled label. One page per adviser cannot establish a house standard.

| Example | Sampled background |
|---|---|
| Moelis | #E2E6F2 |
| Morgan Stanley | #C6ECFF |
| Goldman Sachs | #1F396C |
| Centerview | #FFFFFF |
| Citi | #FFFFFF |
| J.P. Morgan | #FFFFFF |
| Evercore | #EAEAEA |

A blanket ban would reject the Goldman example. Keep primary, section banner, panel heading, grid axis and base cell separate when extracting a style. The current global chromatic sampling threshold of 40 misses the pale blue whose channel spread is 16. Lowering that threshold globally could pull background and compression noise into the brand palette. Automatic region identification remains untested.

## Controlled export

On the 9.5 pt MO-DCF rendering I varied the horizontal axis and vertical WACC strips independently, then together. The light version reverses white text to dark ink. Two neutral controls (#292929 and #E6E6E6) match dark and pale relative luminance to within 0.0005 in linear sRGB, using the same text as the corresponding blue condition. A seventh extra light gray (#F0F0F0) was retained locally. There are no new human ratings. The original had other differences including panel title fills and horizontal rules.

PowerPoint slide XML in the default control matched the archived slide exactly. Across all seven files, removing RGB values left identical slide XML. All 514 PDF words and coordinates matched in the LibreOffice exports. The renderer now accepts this optional override on a verified house profile.

```json
{"grid":{"header":{"fill":"E2E6F2","text":"1E2746"},"band":{"fill":"E2E6F2","text":"1E2746"}}}
```

The two fields are independent and each color pair must be complete. The defaults and base-case settings are unchanged. The change enables a reviewer or approved profile to supply the colors. It does not infer them automatically.

Local outputs and scripts are in corpus/research/b2-review/colour. From the repo root use PYTHONPATH=src:scripts and the existing fontconfig environment for render.py. Export the seven files through LibreOffice with a private profile. Run report.py from the output directory with PyMuPDF. Run atlas.py from the root with PyMuPDF and Pillow. No deal files entered Git.
