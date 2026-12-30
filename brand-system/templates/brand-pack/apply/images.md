# Images, illustrations and social graphics

**Start with "Before you design something people will look at" in `SKILL.md`:** look at the examples, find the idea, then build. A logo, a headline and icons on a plain background is a draft, not a post.

Claude makes these as SVG, HTML/CSS or code-drawn images (Pillow, canvas), and chooses or describes photographs.

1. Palette: brand and neutral colours only. Illustrations use `primary`, `accent` and neutrals. Keep the accent share small (see its description).
2. Text in images: heading font. The type scale is for pages; for posts see point 10. Convert or rasterise text only when the font is available, otherwise the fallback renders.
3. Logo: place the official file, never a redrawn version. Use the inverse on dark or photo backgrounds and keep the clear space.
4. Icons: the brand's icon set and style (see Icons in the summary). Don't mix styles.
5. Photography: follow the imagery style and the "avoid" list when choosing, describing or writing prompts for images.
6. Exports: PNG for graphics with text, SVG when the destination supports it, JPG only for photos.
7. **Pick the logo version** from the summary's "which logo" table: negative on dark or photo backgrounds, symbol for avatars and app icons, vertical for narrow, tall spaces. Judge by the surface right behind it: a dark piece with a light foreground takes the full-colour logo on the light part. For the place and size, follow the examples.
8. **Backgrounds:** start from a brand background in the theme that matches the post, and keep text in its clear area. Common sizes: 1080x1350 (portrait post), 1080x1080 (square), 1200x630 (link preview). If the size you need isn't there, redraw it from the source file; don't stretch or crop another size.
9. **Rendering:** build the piece as HTML and take a screenshot with a browser (Playwright or Chromium) or draw it in code. Deliver the size that was asked for; without one, export at twice the size. **Make sure the brand font really loaded:** a blocked font host falls back silently. If it did, get the font another way (for Google fonts, the npm package `@fontsource-variable/<name>` or `@fontsource/<name>`) and compare the letter shapes with an example.
10. **Sizes for a feed:** people see posts small, on a phone. On a 1080px wide post the headline is 90px or more and nothing is under 26px, whatever the type scale says for pages.
11. **Templates:** if the summary has a post template that matches the request, fill it in. Design freely only when none fits.
