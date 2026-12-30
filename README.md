# brand-system

[![CI](https://github.com/damjangataric/brand-system/actions/workflows/ci.yml/badge.svg)](https://github.com/damjangataric/brand-system/actions/workflows/ci.yml)

**A Claude skill that builds your brand's design system with you, safely and in phases: it captures what you have, proposes what's missing without ever redrawing your logo, checks the result, and shows how complete it is.**

[![One brand's dashboard growing from a neutral default at 0% through Basic and Advanced to Professional at 85%](docs/images/dashboard-demo.gif)](https://damjangataric.github.io/brand-system/demo/)

*One fictional brand, four stages. [Play the live demo](https://damjangataric.github.io/brand-system/demo/) to click through them yourself.*

> Your brand, as structured data Claude can use: confirmed by you, checked, and shareable with your team.

**More than one brand?** Make a separate brand skill for each: your company, a side business, your clients. They can all be on in one Claude account. [How it works](#several-brands).

Created by [Damjan Gataric](https://github.com/damjangataric).

---

## Why

Claude can make decks, documents, web pages, charts and images. Give it well-structured brand data (exact colours with roles, fonts with fallbacks, the right logo for each background) and it uses it well. Give it a PDF or nothing, and you get near-misses: a colour that's almost right, a default font, a logo rebuilt from memory.

Most brands don't have that data. They have a PDF made for designers, often incomplete: a logo and two colours, no dark version, no fallback fonts, no tone of voice. And when an AI fills the gaps on its own, it guesses, and sometimes it quietly redesigns. In our tests, Claude without this skill thickened a logo's wave, turned its circle into a ring and dropped a letter from the favicon, then presented the results as final.

brand-system builds that data with you, **safely**:

- **You confirm; it proposes.** Extracted and generated values wait in a draft until you say yes. The dashboard and every new session remind you what's waiting and what accepting it unlocks.
- **It never redraws your logo.** It recolours flat logos, assembles lockups only from your own symbol and wordmark files, and makes favicons from your symbol, all as proposals.
- **It checks itself.** Contrast in light and dark, fonts and licences, logo legibility at minimum size, background readability.
- **It shows the gaps.** A coverage grid and tiers (Basic, Advanced, Professional) let you build in phases.

The result is packaged as a brand skill your whole team can install.

## What it does

| | |
|---|---|
| **Captures** | Reads your brand guidelines PDF, logo files, PowerPoint/Word templates and images, and proposes colours, fonts, logos and voice for you to confirm |
| **Guides** | Fills the gaps one category at a time with short questions and sensible proposals (a neutral palette from your brand colour, a type scale, a dark theme), always confirmed by you |
| **Guides** | Short interview questions with a recommended answer, a review of whatever you upload, and the next steps offered as choices. The dashboard doubles as a hub: each next step says why it matters, how long it takes and what to have ready, with a Start prompt |
| **Shows progress** | A dashboard that starts neutral and switches to your brand as each part gets defined: coverage grid, tier, next steps, history, check results |
| **Checks** | "Check me" finds gaps and conflicts: colour pairs that fail contrast, fonts without fallbacks or licences, logos with live text, clashing voice rules. Where your brand book disagrees, keep the warning with your reason and it stops coming back |
| **Completes** | Proposes what's missing: single-colour and negative logos, vertical lockups (only from your symbol and wordmark), a favicon set, light and dark themes, subtle brand backgrounds. Proposals wait in a draft until you say yes, and the dashboard reminds you what accepting them unlocks |
| **Remembers your best work** | Keeps finished posts and slides, interesting backgrounds and small brand elements in the pack, each with the idea behind it. Claude looks at them before it designs, so a new account or a colleague doesn't start from a blank page. Nothing to show yet? It draws a starter set for you to choose from |
| **Checks finished files** | "Is this deck on brand?" You get three groups: must fix, worth a look, fine as it is. Then Claude offers a corrected copy, and your file is never changed. PowerPoint, Word and web pages are read exactly, PDFs and images roughly |
| **Keeps templates** | For pieces that should look the same every time. You decide what stays, which text stays word for word and what gets filled in, with limits. Works for social posts and PowerPoint slides |
| **Keeps brands apart** | Every brand has its own pack, dashboard and skill. Adding a second one leaves the first as it is |
| **Packages** | Builds a `<brand>-brand` skill with your tokens, logos, CSS variables and short apply notes for each output type. Install it for yourself, or package it for a team with a one-page `TEAM.md` guide for colleagues |

Colleagues can check files and fill in templates with only the brand skill installed.

It builds the system. It doesn't make your artifacts: once the brand skill is installed, Claude makes them as usual, with your brand data at hand.

## Coverage and tiers

Ten categories, each filled to a depth:

| | 1 · Defined | 2 · Systematic | 3 · Enforced |
|---|---|---|---|
| **Logo** | Primary file | Negative, single colour, symbol for small sizes, minimum size, clear space | Horizontal and vertical versions, favicon, misuse rules, file checks |
| **Colour** | Brand colours | Neutral ramp, 8 colour roles, dark theme | WCAG AA contrast passes |
| **Typography** | Brand font + fallbacks | Heading/body pair, type scale, font sources | Office substitutes, licence checks |
| **Iconography** | Style | Icon set, sizes | Usage rules |
| **Tone of voice** | 3 traits + an example | Words to use/avoid, audiences | Writing rules, no conflicts |
| **Layout & spacing** | Base unit | Spacing scale, corner radius | Grids for web, slides, documents |
| **Imagery** | Style description | Examples, things to avoid | — |
| **Backgrounds** | One brand background, quiet or a drawn scene | Light and dark, 2+ sizes | Usage rules; body text stays at 4.5:1 wherever text may go |
| **Brand elements** | One small detail, like a mark beside the eyebrow text | 3+ elements, usage rules | — |
| **Finished examples** | One piece you're proud of | 3+ pieces, 2+ kinds of output | — |

Elements and examples count toward the coverage, but no tier requires them.

**Basic**: logo, colour and typography defined. **Advanced**: adds systematic colour and type, and a spacing base. **Professional**: adds iconography, voice, imagery and a brand background, with a systematic logo and layout.

Typography is in Basic on purpose: every output contains text, so a brand without a font is off-brand from the first word.

![Dashboard of the fictional example brand at the Professional tier](docs/images/dashboard-example.png)

## Install

**Claude apps:** download [`brand-system.skill`](https://github.com/damjangataric/brand-system/releases/latest/download/brand-system.skill) from the [latest release](https://github.com/damjangataric/brand-system/releases/latest) and add it as a skill where your Claude settings allow uploading skills. On Team and Enterprise plans an admin may need to enable skills or add it for the organisation. The release also has `vertigoat-brand-v<version>.skill`, the brand pack generated from the example brand.

**The brand packs you make** are added the same way, once each, and then work in every new chat. You can keep [several brands](#several-brands) on.

**Claude Code:** install it as a plugin, in a terminal:
```bash
claude plugin install brand-system --marketplace damjangataric/brand-system
```
On an older Claude Code without `--marketplace`, use two steps:
```bash
claude plugin marketplace add damjangataric/brand-system
claude plugin install brand-system@damjangataric
```
Add `--scope project` to the install command to turn it on for everyone who works in the current project, and commit `.claude/settings.json`. Then start a new session, or run `/reload-plugins`. To update, run `claude plugin update brand-system@damjangataric`, or turn on auto-update for the marketplace in `/plugin`.

To copy the files by hand instead:
```bash
git clone https://github.com/damjangataric/brand-system.git
cp -r brand-system/brand-system ~/.claude/skills/          # personal
# or: cp -r brand-system/brand-system .claude/skills/      # this project only
```
If you copied it by hand before, delete that copy when you switch to the plugin, so only one version loads.

Requirements: Python 3.8+ (Claude's code environment has it). Optional: `jsonschema` (stricter validation), `Pillow` and `pypdf` (reading images and PDFs), `cairosvg` or `rsvg-convert` (PNG favicons and backgrounds, and more accurate logo recolouring), `python-pptx` (filling in PowerPoint templates), and Chrome or Chromium (checking web pages as they look, and saving posts as pictures).

## Use

Just ask:

- *"Set up our design system. Here's our brand guidelines PDF and logo."*
- *"I run a bakery, no guidelines yet. We like terracotta and a friendly serif. Get me to Advanced."*
- *"How complete is our brand? What should we do next?"*
- *"Check our design system for problems."*
- *"Here's our logo. We need versions for dark backgrounds, single colour, small sizes, a favicon and a subtle background."*
- *"Here are five posts we like. Add them to our brand, so new ones look as good."*
- *"Is this deck on brand?"* (with the file)
- *"Make this post a template. The headline and the date change, the rest stays."*
- *"Package our brand so the team can install it."*
- *"Add another brand: my client Hive. Here's their logo."*

### Several brands

You install brand-system once and use it for as many brands as you like. Each brand becomes its own skill, such as `vertigoat-brand` and `hive-brand`, and they can all stay on at the same time.

- **To add a brand,** say "Add another brand" and its name. It gets its own pack and dashboard.
- **To pick one,** name it: "Make a post for Hive."
- **To set a default,** write "Use the Vertigoat brand unless I name another" in your Claude instructions. For client work, name the client's brand in that project's instructions.
- **If you don't name one and have no default,** each pack tells Claude to ask, and never to mix two brands in one piece.

Brand packs made before v0.3.3 don't have that rule yet. Open their source pack and package them again.

## What you get

A **source pack**, the folder you keep and come back to:

```
vertigoat/
├── brand.json        logo files and rules, font sources, icons, voice, imagery, layout, history
├── tokens.json       colours, fonts, type scale, spacing, radius (W3C DTCG 2025.10)
├── tokens.dark.json  dark-theme overrides
├── assets/           logo variations, favicon set, backgrounds, elements, finished examples, templates, icons, images
└── dashboard.html    progress dashboard

vertigoat-draft/      proposals waiting for your yes (while a draft is open)
```

And a **brand pack skill**, the thing you install or share:

```
vertigoat-brand/
├── SKILL.md          when to apply the brand + a one-screen summary (roles, fonts, logo, voice, chart colours)
├── overview.png      finished examples, backgrounds and elements in one picture
├── scripts/          the file check and the templates, ready to use
├── css/brand.css     CSS variables for every theme
├── apply/            web · slides · documents · spreadsheets · charts · images · GIF/video · writing
├── brand.json, tokens*.json, assets/
```

Tokens follow the [W3C Design Tokens 2025.10](https://www.designtokens.org/tr/2025.10/) format, so they also work in Figma Tokens Studio, Style Dictionary and other token tools.

Files you download carry a version, so the latest is easy to find: `vertigoat-brand-v1.0.1.skill` for the brand pack, `vertigoat-source-v1.0.1-2026-12-22-174405.zip` for a copy of the source pack. If you change the brand and forget to raise the version, packaging raises it for you.

## Example

[`examples/vertigoat/`](examples/vertigoat) is a complete pack for **Vertigoat**, a made-up software company that gets parcels to places vans give up on. It reaches the Professional tier, has a dark theme, and keeps one check-me warning on purpose (an audience without an example line). Open `examples/vertigoat/dashboard.html` to see the dashboard. It also has two templates, a road notice and a slide with one number. [`examples/off-brand-deck.pptx`](examples/off-brand-deck.pptx) is a Vertigoat deck with mistakes on purpose, to try the file check on.

## Repository layout

```
brand-system/                 the skill (this folder is what gets installed)
├── SKILL.md
├── scripts/                  init, edit, ingest, logo tools, backgrounds, examples and elements, drafts, validate, check, score, render, package, file check, templates
├── references/               per-category guides, ingestion, file check, templates, sharing
├── rules/coverage.json       the coverage grid and tiers, as data
├── schemas/                  JSON Schemas for brand.json and tokens
├── assets/                   dashboard template, neutral default theme
├── templates/brand-pack/     apply notes copied into each brand pack
└── evals/                    test cases (claude plugin eval format)
examples/                     fictional example brand, and a deck with mistakes on purpose
tests/                        unit and regression tests for the scripts (standard library only)
docs/                         spec, images and the live demo (served on GitHub Pages)
```

## How it was tested

Two rounds of side-by-side runs (with and without the skill, on Claude Sonnet, one run each, so directional rather than statistical). The test cases are in `brand-system/evals/`.

| What we tested | Result |
|---|---|
| Building a brand from a guidelines PDF, from scratch, or from a single logo | The skill kept proposals separate from facts, handled Pantone and CMYK honestly, and never redrew the logo. Without it, Claude presented guesses as final and, once, redesigned the logo |
| Reviewing an existing brand ("check me") | After the round-1 fixes, the skill run caught every planted issue (7/7 vs 4/7) |
| A returning user with an unfinished draft | The skill led with the waiting proposals and what accepting them unlocks |
| Making a landing page and a slide deck from the brand | **A tie.** With well-structured brand files, Claude is on-brand with or without the packaged brand skill. The brand-pack deck was sturdier (theme-level colours, safe font substitutes) |

The honest takeaway: the value is in building complete, confirmed, checked brand data, not in some special power of the packaged skill. Testing also found six bugs in the generators (clipped background tiles, a non-palette white, iOS icon corners, a recolour that hid detail, a crash, a wrong count); all are fixed and covered by checks.

## Your data
- **Nothing comes to the author.** The skill has no server, no account and no tracking. Its scripts read and write files where Claude runs, and send nothing anywhere.
- **Claude processes what you share, under your own plan and settings.** On Team and Enterprise plans, Anthropic [doesn't train its models on it by default](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training). On Free, Pro and Max, [you choose in your privacy settings](https://privacy.claude.com/en/articles/12109829-how-do-i-change-my-model-improvement-privacy-settings).
- **Your brand stays in your files.** The source pack and the brand pack are files you keep and share yourself. The skill tells Claude not to copy a confidential brand book into the pack.
- **Fonts can come from the internet.** If your brand uses a Google font, the dashboard and web pages in your brand can load it from the jsDelivr font library or Google Fonts when somebody opens them. That service then sees the person's internet address, not what is on the page.

## Honest limits

- **The file check finds what can be measured:** colours, fonts, the logo, contrast and words. It can't tell a good layout from a poor one, and it knows only your current logo. PDFs and images are checked roughly, and never corrected.
- **A template can't be locked.** Claude keeps to it and shows that nothing else changed, but anyone can open the file and edit it. Word templates aren't supported yet.
- **Not yet run on many real company decks.** The check finds every mistake planted in our test files. Old decks with years of copied slides may surprise it, so look at a finding before you act on it.
- **Fonts.** Commercial and Adobe fonts are never bundled. Outputs use the substitutes and fallbacks you set, and Office files show the fallback on machines without the font.
- **Extraction is a starting point.** CMYK conversions are approximate, Pantone has no exact screen value, and colours read from images drift. Everything extracted needs your yes.
- **Generated logo versions are proposals, not designer files.** Single-colour and negative versions are recoloured from flat SVGs; parts drawn on top of the logo become cut-outs filled with the background colour, not true transparency. Lockups are assembled only from separate symbol and wordmark files, and the proportions are a starting point. Nothing is ever redrawn.
- **No motion identity yet.** GIF and video outputs use your colours, fonts and logo, but movement follows calm defaults.
- **Claude doesn't generate photos.** Imagery guidance shapes how Claude chooses, describes and composes images.

## Roadmap

- Word templates, and swapping an old logo across a folder of files
- Motion category (timing, easing, logo animation)
- Sub-brands and co-branding
- Export to Claude's Design System artifact type, Figma variables and Style Dictionary configs
- Template files (.potx, .dotx) generated from the system

## Contributing

Maintained as time allows. Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). The coverage rules live in `rules/coverage.json`, so proposing a change to what "Systematic" means is a one-file pull request.

## License

[MIT](LICENSE). If you use or adapt brand-system, please credit it as [CITATION.cff](CITATION.cff) describes.
