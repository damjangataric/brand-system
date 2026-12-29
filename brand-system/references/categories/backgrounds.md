# Backgrounds

A brand background makes slides, covers and social posts feel like the brand. There are two jobs: **quiet** ones that text sits on, and **interesting** ones, scenes that make someone stop at a post or a title slide. Both have the same hard test: **body text and muted text must keep 4.5:1 contrast everywhere text may go.**

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | One background | `backgrounds.items[]` |
| 2 Systematic | Light and dark versions, 2+ sizes | one item per theme × size |
| 3 Enforced | 2+ usage rules; every background passes the text-contrast check | `backgrounds.rules[]` |

Each item records `colors` (base, pattern ink, maximum opacity), so check me can prove readability without opening the image.

## Two kinds of background

**Over text** (`layout: over`): quiet patterns and gradients that text can sit on anywhere. The hard rule above applies.
**Beside text** (`layout: beside`): the brand's own image (a cover, banner or key visual), placed on one side and faded into a solid colour. Text goes only in the solid area (`textArea`), never on the image, however busy it is.

A **scene** (`style: scene`) is also beside text: a finished drawing in the brand's style with a calm area kept free. Scenes are for posts, covers, title slides and web heroes.

Busy imagery is fine next to text and wrong under it. Light pages (letterheads, document pages, light content slides) get a **solid** background, not the image: a dark, glowing image doesn't belong on white paper.

## Ask

1. **"Do you already use a cover, banner or key visual?"** If yes, adapt it (below). Ask for the **original without text or logo on it**: cleaning text out of a finished cover leaves smooth patches where detail was.
2. **"Do you have posts with a background you like?"** Take the scene from there: the version without text, and the code if there is any.
3. **If neither, offer to draw two or three scenes** (below). A pack with only quiet patterns gives correct but plain posts.
4. For content slides and pages, offer the clean styles, recommendation first:
   - **solid**: the theme's background colour. Always right for light pages and content slides
   - **gradient**: a soft glow of the brand colour in one corner, the least busy pattern
   - **symbol**, **dots**, **grid**, **lines**, **waves**: quiet patterns, for brands that want a texture
5. "Light, dark or both?" Default to every theme the brand has, with solid for light pages if the image is dark.

Before adapting an image, **name what makes it the brand's** in one line and confirm it with the owner, for example "amber glow on near-black, 3D mesh on the right, space for text on the left". Every result has to keep that. Brands differ: one has a mesh, another a photo, a texture or a shape. The adaptation keeps the image itself and only recomposes it, so it works for any of them.

## Adapt the brand's image

```bash
python scripts/adapt_background.py <pack> cover.png --name cover \
  --uses slide-title,slide-section,doc-cover,web-hero,social-post,social-cover,email-header,slide-content,letterhead
# a finished cover with text baked in: name each area to clean out, as fractions of the image (look at it first)
python scripts/adapt_background.py <pack> cover.png --name cover --remove 0.29,0.30,0.92,0.46 0.86,0.74,0.99,0.92
```

| Use | Size | Text | Image takes |
|---|---|---|---|
| slide-title | 1920×1080 | left | 60%, right |
| slide-section | 1920×1080 | left | 42%, right |
| doc-cover | 1240×1754 (A4) | top | 58%, bottom |
| web-hero | 1920×800 | left | 58%, right |
| social-post | 1080×1080 | top | 58%, bottom |
| social-cover | 1584×396 | left | 55%, right |
| email-header | 1200×400 | left | 48%, right |
| slide-content, letterhead | 1920×1080, A4 | anywhere | none: solid, in every theme |

The script crops around the image's most detailed area (or `--focus x,y`), fades it into a solid colour taken from the image's own edges, records where text may go, and saves a recipe in `backgrounds.recipe` so new sizes can be made later. It says when a use enlarges the image so much that it may look soft; then ask for a larger original.

## Draw scenes

For posts, covers and title slides, when there's no image to adapt or the owner wants more range.

1. **Name the technique and the world in one line** and confirm it: "flat alpine ridges in night blue, one orange road". It comes from the logo, the product and the imagery style, not from a trend.
2. **Draw two or three different scenes** in that technique, each suited to other subjects (a place, a plan, progress). Write them as HTML/SVG with the code in `assets/scenes/`, seeded so the same options give the same picture, and take the size from the address or an option.
3. **Keep a calm area** for text: the top half in portrait and square, the left half in wide formats. Compose each format; don't crop one into another.
4. **Render, look, then save** each size. The script measures the contrast in the calm area from the image and refuses one where text would be hard to read:

```bash
python scripts/showcase.py background <pack> ridges-1080x1350.png --theme dark --text top --clear 0.5 --use "portrait posts" \
  --idea "Alpine ridges at night. Suits launches, events and places" --source <pack>/assets/scenes/backgrounds.html --generated
```
Useful sizes: 1080×1350 (portrait post), 1080×1080, 1920×1080, 1200×630. Always save the source: with it, a new account can draw a new subject in the same style.

`examples/vertigoat/assets/scenes/` in the repository shows how such a file can look.

## Clean backgrounds and patterns

```bash
python scripts/backgrounds.py <pack> --style solid
python scripts/backgrounds.py <pack> --style gradient --sizes 1920x1080,1240x1754
python scripts/backgrounds.py <pack> --style symbol
python scripts/brand_edit.py add <pack> backgrounds.rules "Image backgrounds beside text only, never under it"
python scripts/brand_edit.py add <pack> backgrounds.rules "Light pages and content slides stay solid"
python scripts/brand_edit.py confirm <pack> --backgrounds        # after the owner says yes
```
Default sizes: 1920×1080 (slides, web), 1240×1754 (A4 cover), 1080×1080 (square social), 1200×630 (link previews). The script lowers a pattern's opacity by itself if the requested value would break text contrast, and says so.

Look at every result, then show them (dashboard Backgrounds panel, or the PNGs) and get a yes before confirming.

## Watch for
- **Busy under text is off-brand.** If the owner asks for something stronger, make it a scene beside the text, not a louder pattern under it.
- A dark background needs the **negative** symbol. The script picks it automatically when it exists. Without one, generate it first (`logo_tools.py recolor --colour negative --from <symbol id>`).
- **Don't redraw the brand's own image in code** to get new sizes. (A new scene in the brand's style is fine; an imitation of a specific image isn't.) A generic re-creation loses what makes it the brand's (tested on a real brand: close, but not good enough). Adapt the original instead, or ask for a larger or cleaner one.
- Photos used as content belong to Imagery; a brand's key visual used behind or beside titles belongs here.
