# Templates

A template is a piece that should look the same every time: a road notice, a job post, a customer quote, a slide with one number. Some parts stay, some text stays word for word, and some parts are filled in within limits. Examples are the opposite: they show the level, and every new piece differs. Keep the two apart.

Web pages exported as pictures (social posts) and PowerPoint slides work today. Word doesn't yet.

## Is it a template?
Suggest one when the owner makes the same kind of piece again and again, or when wrong wording has a cost (a legal line, a phone number). Two or three good ones are enough to start. A one-off campaign is an example.

## Make one
1. **Start from a finished piece the owner likes.** "Make this a template." It needs the editable file: HTML or PowerPoint, not a picture. For a picture, offer to rebuild it and have the owner compare.
2. **Propose the three groups, and ask for a yes:**
   - *Stays:* layout, background, logo, colours, sizes.
   - *Word for word:* legal line, address, phone, a fixed label.
   - *You fill in:* each part with a limit and an example. "Headline, up to 24 characters. One picture, optional."
   Ask what it is **for** and what it **isn't** for. That sentence decides when Claude picks it.
3. **Find the limits by trying.** Fill in the longest text that still looks good, and use that number. Try wide letters too.
4. **Mark the parts in the file.**
   - Web page: `data-slot="headline"` on the element whose text changes, or on an `<img>`; `data-exact="legal"` on text that stays; `data-lines="2"` for the most lines a text may take. Keep the page's files in the pack, with relative links. If the brand's font may be shared, put it in `assets/fonts/` with its licence and load it from there, so the picture comes out right without the internet.
   - PowerPoint: name the shape in the Selection Pane, or with python-pptx: `slot:headline`, `exact:legal`. A picture that changes is a picture named `slot:photo`; the new one is cropped to its frame. One look per text box, because new text takes the look of the first word.
5. **Add it, and look at a few filled-in pieces before you show it:**
```bash
python scripts/templates.py parts road-notice.html              # what is marked
python scripts/templates.py add <pack> road-notice.html --id road-notice --name "Road notice" --type "square post" \
  --use-for "Telling couriers that a road is closed or slow. Not for news" --slots slots.json --preview road-notice.png --generated
python scripts/brand_edit.py confirm <pack> --templates         # after the owner's yes
```
`slots.json`: `[{"id": "headline", "label": "What happened", "max": 24}, {"id": "photo", "optional": true}]`

`add` also runs the file check on the template, because a mistake in a template is repeated in every piece.

## Use one
```bash
python scripts/templates.py list --brand <pack>
python scripts/templates.py fill road-notice values.json -o road-notice-obergoat-v1.html --png road-notice-obergoat-v1.png --brand <pack>
python scripts/templates.py verify road-notice <file> --brand <pack>       # after changes by hand
```
`fill` refuses texts over the limit, checks in a browser that they fit, and compares the result with the template. The brand pack carries the script and these steps, so colleagues can do the same.

## Say it plainly
Claude keeps to the template and proves it, but a file can't be locked: anyone can open it and change it. `verify` shows what was changed.
