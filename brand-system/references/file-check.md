# Checking a finished file

"Is this on brand?" is a question about a deck, document, page, PDF or picture. "Check me" is about the design system itself. If the user says "check our brand", ask which of the two they mean.

```bash
python scripts/check_file.py <file> --brand <pack>                       # what is off
python scripts/check_file.py <file> --brand <pack> --fix all             # corrected copy, next version in the name
python scripts/check_file.py <file> --brand <pack> --fix <ids> --use <id>=<value>   # only some, or another brand colour or font
```
Every brand pack made since 0.5.0 carries the same script, so colleagues can check files with only the brand pack installed. Older packs have to be packaged again once.

## What it reads

| File | How |
|---|---|
| PowerPoint, Word | Exact: theme, masters, layouts, styles, tables, groups, charts |
| Web page | Exact when there is a browser on the machine; otherwise read from the code, which misses logos and contrast |
| PDF | Fonts and words, as far as the file tells. Open the pages for the rest. Needs `pypdf` |
| Picture | Rough colours only. Needs `Pillow` |

It looks for colours outside the brand, fonts (the brand's Office substitutes are fine), the logo (stretched, turned, mirrored, recoloured, cropped, too small, on the wrong background), text that is hard to read, and words from the avoid list.

## Answer

1. **Three groups: must fix, worth a look, fine as it is.** Say where, and what the brand says instead. Keep the ids to yourself.
2. **Add what you see.** Open the file as pictures. Layout, photos and tone are yours to judge. "Nothing off brand was found" means no measurable mistakes.
3. **Drop false alarms.** A partner's logo or a chart from another report isn't a mistake.
4. **Offer the corrected copy and wait for a yes.** The original is never changed. Look at every page of the copy: a new font can push text out of its box. Then say what was corrected and what is left: rewriting, a logo to replace, a pair of colours to choose.

## Fine on purpose

The owner can keep something for good, with a reason, the way "check me" warnings are kept:
```bash
python scripts/brand_edit.py allow <pack> colour "#7030A0" --reason "Colour of the partner programme"
python scripts/brand_edit.py allow <pack> font "Courier New" --reason "Code samples"
python scripts/brand_edit.py allow <pack> word "seamless" --reason "Name of a product"
```
Colleagues get it with the next package. `disallow` takes it back. If the same finding keeps coming up, the brand may be missing something: ask whether it should become a brand colour instead.

## Limits to say out loud
- It recognises the brand's current logo files. A former logo that looks different shows up only if its picture is called a logo.
- Decks from years of copying have odd corners. If something looks wrong in the list, look at the slide before you repeat it.
