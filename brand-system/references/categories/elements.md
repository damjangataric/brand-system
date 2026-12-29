# Brand elements

Small details that complete a layout and make it recognisable before anyone reads the logo: a mark beside the eyebrow text (the small line above a headline), a divider with the brand's curve, a marker for dates and places, a frame, a corner. They support a piece. They don't fill it, and they never replace the logo.

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | One element | `elements.items[]` |
| 2 Systematic | 3+ elements, 2+ usage rules | `elements.rules[]` |

## Find them
Look in this order, and propose what you find with a picture of it in use:
1. **The owner's past pieces.** What small detail comes back? That's already an element; it only needs a file and a rule.
2. **The logo.** One letter, one stroke, an angle, a cut corner. Use a part only as a separate small mark, only with the owner's yes, and not right beside the full logo. Copy the shape from the logo file; don't redraw it.
3. **The brand's world.** What it makes or measures, in one simple shape: a route, a scale, a stitch, a coordinate.

Useful kinds: **eyebrow mark**, **marker** (dates, places, steps), **divider**, **edge or corner detail**, **frame** for photos. Three to six are enough.

## Make and save
- SVG, in brand colours, without live text. One file per theme, or `--any` when the same file works on both.
- Draw it at the size it will be used, then check it at half that size. Fine detail disappears.
- Say what it is for, where it goes, how big it is and what to avoid. Without that it ends up everywhere.

```bash
python scripts/showcase.py element <pack> eyebrow-mark --any mark.svg --use "Beside the eyebrow text" \
  --placement "Left of the text, a third taller than its letters, once per piece" --avoid "Right beside the full logo" --generated
python scripts/showcase.py element <pack> waypoint --light waypoint-light.svg --dark waypoint-dark.svg --use "Marks a place, a date or a step"
python scripts/brand_edit.py add <pack> elements.rules "One or two elements per piece, always small"
python scripts/brand_edit.py confirm <pack> --elements        # after the owner says yes
```

## Watch for
- **Decoration without a job.** If you can't finish the sentence "it marks…" or "it divides…", leave it out.
- **Generic shapes.** Dots, blobs and plus signs fit any brand, so they say nothing about this one.
