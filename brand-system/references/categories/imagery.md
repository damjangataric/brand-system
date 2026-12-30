# Imagery

How photos and illustrations should look. Claude doesn't generate photographs, but it chooses, describes, crops and frames images, and makes illustrations in SVG or code, so it needs to know the style.

## Depths
| Depth | Needs | Manifest fields |
|---|---|---|
| 1 Defined | A short style description | `imagery.style` |
| 2 Systematic | 3+ example images, 2+ things to avoid | `imagery.examples[]` (files in `assets/imagery/`), `imagery.avoid[]` |

## Ask
- "Photography, illustration or both? What do they look like?" Prompt with axes: warm / cool light, people / product / place, candid / staged, colour / black and white, flat / detailed illustration.
- "Can you share 3 images that feel right?" For each one, write one line on what it teaches: "Warm light from one side, dark around it."
- "What should images never look like?" Common answers: generic stock handshakes, heavy filters, clip art, AI-looking faces.

## Commands
```bash
python scripts/brand_edit.py set <pack> imagery.style "Natural light, close-up hands and products, warm tones, no posed smiles"
python scripts/showcase.py imagery <pack> photo1.jpg --take "Hands at work, light from a window"
python scripts/brand_edit.py add <pack> imagery.avoid "Generic office stock photos"
```

## Imagery or a finished example?
Ask what the image is for before you save it:

| The image is | It goes to | Command |
|---|---|---|
| A finished piece someone could post or present: a post, cover, slide, banner, usually with text or the logo | Finished examples (`examples.md`) | `showcase.py example` |
| A picture on its own: a photo, an illustration, a diagram or a texture that shows the style | Imagery | `showcase.py imagery` |
| A picture without text that others can put text on | Backgrounds (`backgrounds.md`) | `showcase.py background` |

"Add these examples" means finished examples unless the images are clearly only pictures. If you're not sure, ask one question. **Always tell the owner where each image went and where it shows on the dashboard.** An image in the wrong place: save it in the right one, then `showcase.py remove <pack> imagery <file>`.

Only add images the user owns or is licensed to use. A brand pack gets shared.
