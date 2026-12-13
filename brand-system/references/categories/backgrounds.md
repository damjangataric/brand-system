# Backgrounds

A subtle brand background makes plain slides, covers and social posts feel like the brand without competing with the content. "Subtle" has a hard test here: **body text and muted text must keep 4.5:1 contrast everywhere on the background.**

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | One background | `backgrounds.items[]` |
| 2 Systematic | Light and dark versions, 2+ sizes | one item per theme × size |
| 3 Enforced | 2+ usage rules; every background passes the text-contrast check | `backgrounds.rules[]` |

Each item records `colors` (base, pattern ink, maximum opacity), so check me can prove readability without opening the image.

## Ask
- "Does your brand use a pattern, texture or graphic device already?" If yes, ask for the file and add it as `style: custom` (record its base colour, its strongest pattern colour and that colour's opacity).
- Otherwise offer the generated styles in one line each, with a recommendation:
  - **symbol**: the brand's symbol scattered at low opacity. The most "branded"; needs a symbol variant
  - **dots** or **grid**: quiet and technical
  - **lines**: diagonal hatching, editorial
  - **waves**: soft and organic
  - **gradient**: a soft glow of the brand colour in one corner, the least busy
- "Light, dark or both?" Default to every theme the brand has.

## Commands
```bash
python scripts/backgrounds.py <pack> --style symbol
python scripts/backgrounds.py <pack> --style dots --opacity 0.06 --sizes 1920x1080,1240x1754
python scripts/brand_edit.py add <pack> backgrounds.rules "Title, section and cover pages only; content pages stay plain"
python scripts/brand_edit.py add <pack> backgrounds.rules "Never under photos, charts or long text"
python scripts/brand_edit.py confirm <pack> --backgrounds        # after the owner says yes
```
Default sizes: 1920×1080 (slides, web), 1240×1754 (A4 cover), 1080×1080 (square social), 1200×630 (link previews). The script lowers the opacity by itself if the requested value would break text contrast, and says so.

Show the results (dashboard Backgrounds panel, or the PNGs) and get a yes before confirming.

## Watch for
- **Busy is off-brand.** If the owner asks for something stronger, keep it to title and section pages, and keep the check passing.
- A dark background needs the **negative** symbol. The script picks it automatically when it exists. Without one, generate it first (`logo_tools.py recolor --colour negative --from <symbol id>`).
- Photos as backgrounds belong to Imagery, not here.
