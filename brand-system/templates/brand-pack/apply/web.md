# Web pages, dashboards and HTML artifacts

1. Paste `css/brand.css` into the page's `<style>` (or link it). It defines `--color-*`, `--font-*`, `--spacing-*` and `--radius-*` for the default theme, and the dark theme under `[data-theme="dark"]` when the brand has one.
2. Style with the variables, never raw hex: `background: var(--color-background); color: var(--color-text);` Buttons and key highlights use `--color-primary` with `--color-on-primary` text.
3. Fonts: use `var(--font-heading)` and `var(--font-body)`. For Google fonts, load them from `https://cdn.jsdelivr.net/npm/@fontsource/<family-slug>@5/<weight>.css` (e.g. `@fontsource/inter@5/400.css`), a host most artifact previews allow. The fallback stack covers the rest.
4. Spacing and corners come from `--spacing-*` and `--radius-*` only. Mixing in other values is what makes a page look assembled.
5. Logo: inline the SVG from `assets/` or reference it as `<img>`. Use the inverse version on dark sections. Respect minimum size and clear space.
6. Charts inside dashboards: follow `apply/charts.md`.
7. Accent is for highlights. Never use it for body text unless the summary says it passes contrast.
