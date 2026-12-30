# brand-system spec (v0.2)

For contributors. Users never need to read this; the skill handles it.

## 1. Source pack

A folder holding:

| File | Format | Required |
|---|---|---|
| `brand.json` | Manifest, validated by `schemas/brand.schema.json` | yes |
| `tokens.json` (name set in `brand.json` → `tokens.base`) | W3C DTCG 2025.10, validated by `schemas/tokens.schema.json` | yes (may be `{}`) |
| `tokens.<theme>.json` | DTCG overrides layered on the base, listed in `tokens.themes` | no |
| `assets/` | Logos, icons, imagery referenced from `brand.json` by relative path | no |

### Why two files
DTCG is the interoperable standard for *tokens*: colours, dimensions, fonts, typography. Logo files, icon rules, voice, imagery and history aren't tokens. Forcing them into `$extensions` would hide them from people and tools. So: tokens in DTCG, everything else in a small manifest.

### Token conventions
| Path | Type | Notes |
|---|---|---|
| `color.brand.<name>` | color | The brand's own colour names where it has them |
| `color.neutral.<50…900>` | color | Ramp; `derive` tints it toward the primary hue |
| `color.role.<role>` | color (alias) | `background, surface, text, text-muted, primary, on-primary, accent, border` |
| `font.family.<heading/body/…>` | fontFamily | Array: brand font first, generic family last |
| `typography.<display/h1/h2/h3/body/caption>` | typography | `fontFamily` aliases a `font.family` token |
| `spacing.base`, `spacing.<xs…2xl>` | dimension | |
| `radius.<sm/md/lg>` | dimension | |

Colour values use the 2025.10 object form (`colorSpace`, `components`, `hex`). `hex` is always written, so simple tools can read it.

Themes: a theme is the base plus its listed files, in order. Dark files contain only the roles that change. (The DTCG Resolver Module expresses the same idea; exporting a resolver file is on the roadmap.)

### Logo variants (schema 0.2)
`logo.variants[]`: `{id, file, layout: horizontal|vertical|symbol|wordmark, colour: full|mono|negative, background: light|dark|any, primary?, minSize?, generated?, note?}`. Exactly one variant is `primary`. `generated` marks a proposal made by a script; `brand_edit.py confirm` (or accepting a draft) turns it into a `note`. `logo.favicon`: `{svg, ico?, png: {size: file}, source}`. Schema 0.1's fixed `primary/mono/inverse/mark` keys are rejected with a migration hint.

### Backgrounds
`backgrounds.items[]`: `{id, file, svg?, theme, style, size, use, colors: {base, ink, opacity}, generated?}` and `backgrounds.rules[]`. `colors` lets check me prove readability without opening the image: text roles must reach 4.5:1 against both `base` and `ink` blended over `base` at `opacity`. `backgrounds.py` lowers the opacity by itself until that holds.

### Scenes, elements and examples (since 0.4.0)
A drawn scene is a background with `style: "scene"`, `layout: "beside"`, a `textArea`, an `idea` and, where there is one, a `source` to redraw it from. `showcase.py background` measures `colors` from the pixels in the text area: `base` is the typical colour and `ink` the hardest one to read on, at opacity 1.

`elements.items[]`: `{id, files: {<theme>|any: path}, use, placement?, avoid?, generated?}` and `elements.rules[]`.

`examples.items[]`: `{id, file, source?, type, size, idea, take?, elements?, generated?}` and `examples.rules[]`. `idea` says how the picture carries the subject, `take` what to repeat for another one. Packaging draws `overview.png` from all three (needs Pillow; SVG elements also need cairosvg or rsvg-convert).

### Templates and exceptions (since 0.5.0)
`templates.items[]`: `{id, name, type, useFor, file, slots, exact?, keep?, preview?, size?, generated?}`. `slots[]`: `{id, label, kind?: text|image, max?, optional?, example?, note?}`. `exact[]`: `{id, text}`, read from the file when the template is added. Parts are marked in the file itself: `data-slot`, `data-exact` and `data-lines` in HTML, shape names `slot:<id>` and `exact:<id>` in PowerPoint. Templates don't count toward the coverage.

`decisions.allowedInFiles[]`: `{kind: colour|font|word, value, reason, date}`, written by `brand_edit.py allow`.

### Drafts
`draft.py start` copies the pack to `<pack>-draft/` (marked `draft: {of, started}`), and the real pack gets `pendingDraft: {path, started}`. `status` diffs the two by category (manifest sections, token groups, asset folders) and scores the draft to show what accepting unlocks. `accept` / `discard` work per category. `score_coverage.py` adds a `draft` block to state.json and puts "review the draft" first in Next; the dashboard shows a banner.

## 2. Coverage

`rules/coverage.json` defines categories, criteria and tiers as data. Criterion tests:

| Test | Meaning |
|---|---|
| `{"manifest": "a.b.c"}` | Path in brand.json is present and non-empty |
| `{"manifest": "…", "minItems": n}` | List with at least n items |
| `{"tokens": "group", "minTokens": n}` | At least n tokens under a group (base file) |
| `{"tokensAll": [paths]}` | All token paths exist |
| `{"minThemes": n}` | At least n themes |
| `{"logoVariant": {layout?, colour?, background?}}` | Any logo variant matching every given attribute (`{}` = any logo) |
| `{"background": {"theme": t}}`, `{"backgroundSizes": n}` | A background for theme t; n distinct sizes |
| `{"exampleTypes": n}` | Finished examples of n distinct types |
| `{"check": "name"}` | The named check-me check has no errors (only counts once lower criteria are met) |
| `{"anyOf": […]}`, `{"allOf": […]}` | Combinators |

Depth is cumulative: depth N needs every criterion at depths 1…N. Progress % = filled cells / total cells. A tier is earned when every category meets its minimum depth. Verified = a tier is earned and check me has no errors.

Next steps: check-me errors first; then unmet criteria toward the target tier (the goal, or the next tier once the goal is reached), spread one per category per round; then items that deepen categories toward their maximum. Categories with a `priority` in coverage.json (examples, elements) lead each round. Check-type criteria never appear as steps.

## 3. Check me

`scripts/check_system.py`: each check returns issues `{severity, category, check, text, fix?}`.

| Check | Errors | Warnings |
|---|---|---|
| contrast | Role pairs under threshold (text/background 4.5, text/surface 4.5, text-muted/background 4.5, on-primary/primary 4.5, primary/background 3, accent/background 3, accent/surface 3) | Accent between 3 and 4.5 (not for body text); other brand colours between 3 and 4.5 on the background; border/background under 1.3 (faint dividers) |
| font_fallbacks | Family with no fallback | Stack not ending in a generic family |
| fonts | Commercial/Adobe font without slides/documents substitute | Font not declared; no licence noted |
| logo | Missing file; a variant under 3:1 on the background it's made for; missing favicon files | Raster logo; live `<text>`; logo text under ~6px at the minimum size; embedded raster; no dark-background version; favicon not made from a symbol |
| backgrounds | Missing file; unknown theme; text or muted text under 4.5:1 where the pattern is strongest | |
| elements | | No version for one of the themes; live `<text>` in an SVG |
| examples | | Names an element the brand doesn't have |
| iconography | Line style without stroke width; missing icon folder | |
| voice | Word in both use and avoid | Audience without an example |
| spacing | | Steps off the half-base grid |

### Checking a finished file (since 0.5.0)
`scripts/check_file.py <file> [--brand DIR] [--json] [--fix all|IDS] [--use ID=VALUE] [--skip IDS] [-o OUT]`. Exit code 0: nothing to fix, 1: something to fix, 2: can't be checked. Without `--brand` it uses the folder above `scripts/`, which is the brand inside a brand pack.

`read_office.py` (standard library) and `read_web.py` turn every format into one list of facts: colours, fonts, text and background pairs, images, texts. Office colours are followed through shape, layout, master and theme, with tints. Web pages are opened in a browser without internet access when there is one (`browser.py`; `BRAND_SYSTEM_BROWSER` sets another one, `none` switches it off).

| Finding | Must fix | Worth a look |
|---|---|---|
| colour | Not in the tokens, in text, shapes, tables or a chart that follows the file's theme | Black and white, mixes of two brand colours, tints, colours set inside a chart, a diagram or a drawing |
| font | Not a brand font or its substitute for this format | A fallback font; fonts inside charts |
| logo | Stretched, turned, mirrored, recoloured, cropped, too small, under 1.6:1 on its background | A picture called a logo that isn't one of the brand's files |
| contrast | Under 4.5:1, or 3:1 for large text, where the background is a plain colour | |
| word | On the avoid list | |

The logo is recognised by shape (`logo_marks.py`), so a re-saved or resized copy counts. Packaging saves the shapes in `logo-marks.json`, so SVG logos don't have to be drawn again. A corrected copy changes colours, fonts, the theme and the logo's proportions or rotation, and nothing else in the file.

## 4. Dashboard

`scripts/render_dashboard.py` fills `assets/dashboard.html` with the state from `score_coverage.py`, theme variables and logos (as data URIs, so no SVG script can run). Blocks: header (logo, name, tier badge, checked badge, theme toggle), draft banner (when a draft is open), goal (percent + tier track), coverage grid (click a row for criteria), your system (swatches, type sample, light and dark previews side by side), logo variations (primary, secondary, brandmark, favicon, each with where it goes; missing ones dashed with a prompt, proposals marked; roles come from `brandlib.logo_roles`, and the file for each theme from `brandlib.variant_on`; a logo without a version for the theme stays on the background it is made for, and the card says so), logo for the other background and one-colour use, examples, imagery and elements (all pictured, up to 12 of each, then a count), backgrounds (each design once, named after its scene or its brand colour), next, done, check me, and a footer with a prompt for adding another brand.

The page opens in the brand's `tokens.defaultTheme` and marks it as the default in the light and dark previews. The viewer's own system setting doesn't change that; the switch does.

Switching from default to brand:
- Colour depth 0: neutral default theme
- Colour depth 1: default neutrals, primary = first brand colour, accent = next brand colour with ≥3:1 on the background
- Colour depth ≥2: the brand's own roles, every theme
- Typography depth ≥1: brand fonts (fontsource on jsdelivr for Google fonts)
- Logo depth ≥1: the logo mark if present, else the primary logo; the inverse version in the dark theme

## 5. Brand pack

One brand per source pack, one pack per folder. `init_brand.py` makes the slug from the name (accents removed, Cyrillic written in Latin letters), and refuses a slug that a pack in a neighbouring folder uses, a folder inside another pack, and a name it can't turn into a slug without `--slug`. The slug names the installed skill, so it has to differ between brands on one account.

`scripts/package_brand.py` → `<slug>-brand/` + `<slug>-brand-v<version>.skill`. The version goes in the file name and metadata, never in the skill name; `versioning.py` raises the patch number when the brand changed since it was last packaged under that version. `save_copy.py` makes dated copies of the source pack and dashboard. The SKILL.md description is generated from the brand name and defined categories (JSON-quoted for safe YAML), and `metadata.generated-by` names brand-system, its version and its repository. The body is a summary made from the data, plus pointers to `apply/*.md`. It opens with a rule for several installed packs: one brand per output, chosen by what the user names, then who the output is for, then the project's or the user's default, otherwise ask. Undefined categories say "Not defined" with a neutral default, so the consuming Claude never invents brand rules. Contrast warnings become "Contrast limits". The Logo section is a "which logo to use" table by situation (light/dark, wide/tall, one colour, small); Backgrounds lists each file by theme and size. `css/brand.css` exposes `--brand-background` per theme and a `.brand-background` class. Commercial font files are excluded. `scripts/` holds the file check and the templates with everything they need.

### Filling in a template
`templates.py fill` checks the values against the limits, puts them in, inlines every local file (HTML), and compares the result with the template with all slots emptied. If anything else differs, the result isn't kept. `verify` makes the same comparison for a file that was edited by hand. With a browser it also reports text that doesn't fit and fonts that didn't load.
