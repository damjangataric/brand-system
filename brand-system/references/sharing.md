# Packaging and sharing the brand

The working folder (brand.json, tokens, assets) is turned into a **brand pack skill** named `<slug>-brand`. That pack is what makes outputs on-brand: once it's installed, Claude loads it whenever someone creates something for that brand, in any chat.

## Build it
```bash
python scripts/package_brand.py <pack> -o dist/
```
This writes `dist/<slug>-brand/` and `dist/<slug>-brand.skill` (a zip of that folder). The pack contains:

| File | Purpose |
|---|---|
| `SKILL.md` | Trigger description and a one-screen brand summary (colours with hex, fonts, logo rules, voice) |
| `brand.json`, `tokens*.json` | The full system (DTCG tokens open in Figma Tokens Studio, Style Dictionary and others) |
| `assets/` | Logos, icons, example imagery |
| `css/brand.css` | CSS variables for every theme, ready to paste into web outputs |
| `apply/*.md` | Short notes on applying the system to web pages, slides, documents, spreadsheets, charts, images/SVG, and GIF/video |

The `.skill` file and folder contain only what the brand owner put in. Fonts with `commercial` or `adobe-fonts` sources are never bundled.

## Share it
- **Individual:** they can add the `.skill` file as a skill in their Claude settings (wherever their app lets them upload skills).
- **Team or organisation:** an admin can add it as an organisation skill so everyone gets it. Who can do this depends on the organisation's settings.
- **Claude Code:** copy the `<slug>-brand/` folder into `.claude/skills/` (project) or `~/.claude/skills/` (personal).

Describe these as options. You can't see the user's plan or settings, so don't promise any of them works.

## Updating
Re-run setup or upgrade on the working folder, then package again. The version in brand.json goes up with each `log --bump`, and the pack's SKILL.md shows it, so people can tell which version they have.

## Claude's built-in Design System type
If the user's Claude has a Design System artifact type, mention that it's a good place to browse the system visually. The brand pack is what carries the system into every chat and into Claude Code. Exporting to that type is on the roadmap.
