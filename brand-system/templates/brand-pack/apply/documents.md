# Documents, reports and PDFs

Applies to .docx, PDFs, Docs artifacts and long-form pages.

1. **Define styles, then use them.** Set Heading 1–3, Normal, Caption and Table styles from the type scale (heading font for headings, body font for body). Direct formatting on paragraphs drifts. In python-docx, edit `document.styles[...]`.
2. Fonts: in .docx, use the substitute from `typography.substitutions.documents` (or a widely installed fallback) when the brand font isn't commonly installed, and mention it. In PDFs you render yourself, embed the brand font if its licence allows (Google fonts do).
3. Colour, sparingly: headings in `text` or `primary`; links in `primary`; `accent` only for callouts. Body text stays `text` on `background`.
4. Page: margins from `layout.grids.documents` when defined, otherwise 25 mm. Logo in the header or on the cover only, at or above minimum size.
5. Tables: header row `surface`, rules in `border`, no heavy fills.
6. Wording follows `apply/writing.md`.
