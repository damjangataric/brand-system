# brand-system

**A Claude skill that helps you build your brand's design system in phases, shows how complete it is, and makes everything made with Claude come out on-brand.**

![The dashboard switching from a neutral default to each brand as it gets defined](docs/images/dashboard-flip.gif)

> See how complete your brand is, build it in phases, and have every Claude output (deck, doc, page, chart) come out on-brand.

---

## Why

Claude can make decks, documents, web pages, charts, images and video. Without your brand it makes them in *a* style, not *yours*: a near-miss colour, a default font, a logo rebuilt from memory, a voice that sounds like everyone else.

Most brands do have guidelines. They're usually a PDF made for designers, and they're often incomplete: a logo and two colours, no rules for dark backgrounds, no fallback fonts, no tone of voice. brand-system turns what you have into a structured system Claude can actually use, shows you what's missing, and helps you fill it in when you're ready.

## What it does

| | |
|---|---|
| **Captures** | Reads your brand guidelines PDF, logo files, PowerPoint/Word templates and images, and proposes colours, fonts, logos and voice for you to confirm |
| **Guides** | Fills the gaps one category at a time with short questions and sensible proposals (a neutral palette from your brand colour, a type scale, a dark theme), always confirmed by you |
| **Shows progress** | A dashboard that starts neutral and switches to your brand as each part gets defined: coverage grid, tier, next steps, history, check results |
| **Checks** | "Check me" finds gaps and conflicts: colour pairs that fail contrast, fonts without fallbacks or licences, logos with live text, clashing voice rules |
| **Completes** | Proposes what's missing: single-colour and negative logos, vertical lockups (only from your symbol and wordmark), a favicon set, light and dark themes, subtle brand backgrounds. Proposals wait in a draft until you say yes, and the dashboard reminds you what accepting them unlocks |
| **Packages** | Builds a `<brand>-brand` skill with your tokens, logos, CSS variables and short apply notes for each output type. Install it for yourself or share it with your team |

It builds the system. It doesn't make your artifacts: once the brand skill is installed, Claude makes them as usual, on-brand.

## Coverage and tiers

Eight categories, each filled to a depth:

| | 1 · Defined | 2 · Systematic | 3 · Enforced |
|---|---|---|---|
| **Logo** | Primary file | Negative, single colour, symbol for small sizes, minimum size, clear space | Horizontal and vertical versions, favicon, misuse rules, file checks |
| **Colour** | Brand colours | Neutral ramp, 8 colour roles, dark theme | WCAG AA contrast passes |
| **Typography** | Brand font + fallbacks | Heading/body pair, type scale, font sources | Office substitutes, licence checks |
| **Iconography** | Style | Icon set, sizes | Usage rules |
| **Tone of voice** | 3 traits + an example | Words to use/avoid, audiences | Writing rules, no conflicts |
| **Layout & spacing** | Base unit | Spacing scale, corner radius | Grids for web, slides, documents |
| **Imagery** | Style description | Examples, things to avoid | — |
| **Backgrounds** | One subtle brand background | Light and dark, 2+ sizes | Usage rules; body text stays at 4.5:1 on every background |

**Basic**: logo, colour and typography defined. **Advanced**: adds systematic colour and type, and a spacing base. **Professional**: adds iconography, voice, imagery and a brand background, with a systematic logo and layout.

Typography is in Basic on purpose: every output contains text, so a brand without a font is off-brand from the first word.

![Dashboard of the fictional example brand at the Advanced tier](docs/images/dashboard-acme.png)

## Install

**Claude apps:** download `brand-system.skill` from the [latest release](../../releases) and add it as a skill, where your Claude settings allow uploading skills. On Team and Enterprise plans an admin may need to enable skills or add it for the organisation.

**Claude Code:**
```bash
git clone https://github.com/damjangataric/brand-system.git
cp -r brand-system/brand-system ~/.claude/skills/          # personal
# or: cp -r brand-system/brand-system .claude/skills/      # this project only
```

Requirements: Python 3.8+ (Claude's code environment has it). Optional: `jsonschema` (stricter validation), `Pillow` and `pypdf` (reading images and PDFs).

## Use

Just ask:

- *"Set up our design system. Here's our brand guidelines PDF and logo."*
- *"I run a bakery, no guidelines yet. We like terracotta and a friendly serif. Get me to Advanced."*
- *"How complete is our brand? What should we do next?"*
- *"Check our design system for problems."*
- *"Here's our logo. We need versions for dark backgrounds, single colour, small sizes, a favicon and a subtle background."*
- *"Package our brand so the team can install it."*

## What you get

A **source pack**, the folder you keep and come back to:

```
acme/
├── brand.json        logo files and rules, font sources, icons, voice, imagery, layout, history
├── tokens.json       colours, fonts, type scale, spacing, radius (W3C DTCG 2025.10)
├── tokens.dark.json  dark-theme overrides
├── assets/           logo variations, favicon set, backgrounds, icons, example images
└── dashboard.html    progress dashboard

acme-draft/           proposals waiting for your yes (while a draft is open)
```

And a **brand pack skill**, the thing you install or share:

```
acme-brand/
├── SKILL.md          when to apply the brand + a one-screen summary (roles, fonts, logo, voice, chart colours)
├── css/brand.css     CSS variables for every theme
├── apply/            web · slides · documents · spreadsheets · charts · images · GIF/video · writing
├── brand.json, tokens*.json, assets/
```

Tokens follow the [W3C Design Tokens 2025.10](https://www.designtokens.org/tr/2025.10/) format, so they also work in Figma Tokens Studio, Style Dictionary and other token tools.

## Example

[`examples/acme/`](examples/acme) is a complete pack for **ACME Coffee Co.**, a fictional brand at the Advanced tier, with a dark theme and some deliberate check-me warnings (live logo text, a tagline too small at minimum size, faint borders). Open `examples/acme/dashboard.html` to see the dashboard.

## Repository layout

```
brand-system/                 the skill (this folder is what gets installed)
├── SKILL.md
├── scripts/                  init, edit, ingest, logo tools, backgrounds, drafts, validate, check, score, render, package
├── references/               per-category guides, ingestion, sharing
├── rules/coverage.json       the coverage grid and tiers, as data
├── schemas/                  JSON Schemas for brand.json and tokens
├── assets/                   dashboard template, neutral default theme
├── templates/brand-pack/     apply notes copied into each brand pack
└── evals/                    test cases (claude plugin eval format)
examples/acme/             fictional example brand
docs/                         spec and images
```

## Honest limits

- **It checks the system, not finished files.** "Check me" audits the design system. It doesn't yet open a finished deck and flag off-brand colours.
- **Fonts.** Commercial and Adobe fonts are never bundled. Outputs use the substitutes and fallbacks you set, and Office files show the fallback on machines without the font.
- **Extraction is a starting point.** CMYK conversions are approximate, Pantone has no exact screen value, and colours read from images drift. Everything extracted needs your yes.
- **Generated logo versions are proposals, not designer files.** Single-colour and negative versions are recoloured from flat SVGs; parts drawn on top of the logo become cut-outs filled with the background colour, not true transparency. Lockups are assembled only from separate symbol and wordmark files, and the proportions are a starting point. Nothing is ever redrawn.
- **No motion identity yet.** GIF and video outputs use your colours, fonts and logo, but movement follows calm defaults.
- **Claude doesn't generate photos.** Imagery guidance shapes how Claude chooses, describes and composes images.

## Roadmap

- Check finished artifacts (HTML, PPTX, DOCX) against the brand
- Motion category (timing, easing, logo animation)
- Sub-brands and co-branding
- Export to Claude's Design System artifact type, Figma variables and Style Dictionary configs
- Template files (.potx, .dotx) generated from the system

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). The coverage rules live in `rules/coverage.json`, so proposing a change to what "Systematic" means is a one-file pull request.

## License

[MIT](LICENSE)
