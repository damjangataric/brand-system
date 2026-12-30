# Finished examples

Rules keep a design correct. Examples make it good. The same brand pack gives a plain result on a new account and a strong one on an account with months of earlier work, because the strong one has something to look at. This category puts that work in the pack, so every account and every colleague starts from it.

## Depths
| Depth | Needs | Where |
|---|---|---|
| 1 Defined | One finished example | `examples.items[]` |
| 2 Systematic | 3+ examples, 2+ kinds of output | posts, link previews, title slides, covers, banners |

## Ask
1. **"Which finished pieces are you proud of? Upload three to six: posts, covers, slides, banners."** Images are enough. The editable file is even better (HTML, SVG, PowerPoint), because the next piece can start from it. If earlier pieces were made with Claude in another chat, that chat has the code: ask the owner to bring the HTML as well as the image.
2. For each one: "What do you like about it?" Their answer becomes `--take`, in their words.
3. **None yet?** Offer a starter set (below).

Say it once: the examples travel with the pack, so everyone who gets the pack sees them. Leave out anything confidential, such as a client's name or numbers that aren't public.

A photo, illustration or diagram on its own is imagery, not a finished example: see the table in `imagery.md`. When someone shares several images, sort them one by one, then say where each went.

## Read each one before you save it
Look at the image and write two lines. They matter as much as the picture, because they stop the next piece from being a copy:
- **idea**: how the picture says what the piece is about. "The mountain is drawn in the brand's mesh, and the ski run is the timeline." Not "mountains and an orange line".
- **take**: what to do again for another subject. "One glowing scene low in the frame, a calm dark top for the text."

Then look for what several pieces share. A mark that keeps coming back is a brand element (`elements.md`). A scene that would work without its text is a background (`backgrounds.md`). Offer to save those too.

```bash
python scripts/showcase.py example <pack> post.png --type "social post, portrait" --source post.html --elements eyebrow-mark \
  --idea "One parcel, two houses: the solid line goes where somebody is in" \
  --take "The scene explains the feature without the words"
python scripts/brand_edit.py add <pack> examples.rules "One accent-coloured idea per piece"
python scripts/showcase.py sheet <pack>      # everything in one picture: look at it before you show it
```

A source that uses other files (styles, scripts, logos) belongs inside the pack, in `assets/examples/`, with relative links. Check that it still renders from there.

## Make a starter set
For a brand with nothing to show yet, or whose pieces the owner doesn't like. Work in a draft, and use `--generated`.

1. **Write down the brand's visual world in one line**, from its own material: logo shapes, name, product, imagery style. "Night-blue alpine ridges, one orange road." Confirm it with the owner before drawing.
2. **Propose three to five pieces about real subjects of theirs**, each a different kind of problem: a launch, a number, a job, a title slide, a plain notice. Different formats, and light and dark if the brand has both.
3. **Give each one an idea** before any layout: which single picture says this, and could only be this brand's? If the answer is a generic icon, keep looking. One of them should work with type alone, so the set doesn't teach that everything needs a picture.
4. **Draw with one or two techniques,** not five. Keep the drawing code in one file in the pack (`assets/scenes/`) that every example uses, with a comment on what each function is for. That file is what lets a new account draw a new subject in the same hand.
5. **Look at every piece at full size and as a thumbnail,** then at the sheet. Fix text on busy areas, clumsy crossings, and pieces that look like each other.
6. **Show the sheet and ask per piece:** keep, change or drop. Only a yes gets it into the pack: `brand_edit.py confirm <pack> --examples --elements --backgrounds`, or accept the draft.

## Keep it alive
When something made with the pack turns out well, add it. When there are more than about ten, replace the weakest instead of adding: a few strong examples teach more than many average ones.

## Watch for
- **Examples that all look the same** teach a template. Prefer range. If a piece should look the same every time, make it a template (`references/templates.md`).
- **Old style.** An example that breaks today's rules teaches the wrong thing. Leave it out, however good it is.
- **Photos of people** need their permission before they travel in a shared pack.
