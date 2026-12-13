# Slides and presentations

Applies to .pptx files, Slides artifacts and HTML decks.

1. **Set colours in the theme or master, not on each shape.** In python-pptx, set the theme colour scheme (dk1 = text, lt1 = background, dk2 = primary, lt2 = surface, accent1 = primary, accent2 = accent, accent3+ = chart series) and fonts (major = heading, minor = body). Per-shape colours drift and can't be re-themed.
2. Fonts: the brand font first. If it isn't a font the viewer's computer will have (Google, Adobe or commercial fonts in a .pptx), use the substitute from `typography.substitutions.slides` in the summary, or the first widely installed font in the fallback stack. Say so when handing over.
3. Layout: title top-left on the grid margin; one idea per slide; generous space (`spacing.xl` and up between blocks).
4. Logo: one placement, consistently (usually a corner of the title and closing slides, small on content slides). Inverse logo on dark slides. Never stretch.
5. Backgrounds: mostly `background`; use `primary` for section dividers with `on-primary` text.
6. Charts: `apply/charts.md`. Tables: header row in `surface` with `text`, borders in `border`.
7. HTML or Slides-artifact decks: also follow `apply/web.md` for CSS variables.
