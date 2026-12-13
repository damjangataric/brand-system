# Logo

The logo is the most recognisable part of the brand and the easiest to misuse: wrong background, stretched, too small, or rebuilt from a screenshot.

## Depths
| Depth | Needs | Manifest fields |
|---|---|---|
| 1 Defined | Primary logo file | `logo.primary.file` |
| 2 Systematic | A version for dark backgrounds (mono or inverse), minimum size, clear space | `logo.inverse` or `logo.mono`, `logo.minSize`, `logo.clearSpace` |
| 3 Enforced | 3+ misuse rules, files pass check | `logo.misuse[]` |

Optional: `logo.mark` (symbol only, for favicons, avatars, small spaces).

## Ask (one or two questions at a time)
- "Do you have the logo as SVG? If not, the largest PNG you have." (SVG scales cleanly; PNG blurs when enlarged.)
- "Is there a version for dark backgrounds?" If not, offer: for simple flat logos you can make a one-colour version by recolouring the SVG fills to white. Show it and ask before saving it as `inverse`.
- "Smallest size it should appear at?" If unknown, propose 24px for a mark, 96px wide for a wordmark.
- "How much empty space around it?" If unknown, propose "the height of the logo's main letter/symbol on all sides".
- For depth 3: "What should people never do with it?" Offer common ones to pick from: stretch or squash, recolour outside the palette, add effects (shadow, glow, outline), place on busy photos without a backing, rotate, rebuild the wordmark in another font.

## Commands
```bash
python scripts/brand_edit.py logo <pack> primary path/to/logo.svg --background light
python scripts/brand_edit.py logo <pack> inverse path/to/logo-white.svg --background dark
python scripts/brand_edit.py set <pack> logo.minSize '{"value": 96, "unit": "px", "appliesTo": "primary"}'
python scripts/brand_edit.py set <pack> logo.clearSpace "Height of the symbol on all sides"
python scripts/brand_edit.py add <pack> logo.misuse "Don't stretch or squash"
```

## Watch for
- **Live text in SVG** (`<text>` elements): the logo renders in whatever font the viewer has. Check me warns. Ask for an outlined export; don't silently redraw a wordmark.
- **Raster inside SVG** (`<image>`): an SVG wrapper around a PNG. Treat as a PNG.
- **Never redraw or "improve" a logo** unless the user asks. Recolouring flat fills for an inverse version is fine *with confirmation*; re-typesetting a wordmark is not.
- Logos from a PDF brand book: extracted images are often low-res previews. Say so and ask for the source file.
