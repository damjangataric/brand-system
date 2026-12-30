# Changelog

All notable changes to brand-system. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow [Semantic Versioning](https://semver.org/): patch releases are fixes only, and new features wait for the next minor release.

Each section below becomes the notes of its GitHub release, so write it for the people who install the skill.

## [0.5.1] - 2026-12-31

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Fixed**
- **Images you add now show on the dashboard.** Photos and illustrations saved as imagery counted towards your coverage, but the dashboard never pictured them. They now have their own row, each with a line on what it teaches about the style.
- **Nothing is left out without a word.** The dashboard stopped after eight examples and eight elements, and showed one background per theme. It now shows up to twelve of each, and says how many more there are.
- **Backgrounds have clear names.** Each one is named after its scene, or after your own colour if it is filled with one, instead of only "Light" or "Dark".
- **Added images go to the right place.** Claude now tells finished pieces, such as a post or a slide, from pictures that only show the style, and says where it saved each one.

**To get this for a brand you already have:** update the skill, open your source pack, and say "Refresh the dashboard". If a finished post was saved as imagery, say "Move it to the finished examples".

## [0.5.0] - 2026-12-30

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Added**
- **"Is this on brand?"** Give Claude a finished PowerPoint, Word file or web page and it lists what must be fixed, what is worth a look and what is fine: colours, fonts, the logo, text that is hard to read, and words you avoid. PDFs and images get a rough check.
- **A corrected copy, if you want one.** Claude asks first and saves a new file with the next version in its name. Your original is never changed. What needs a person, like rewriting a sentence, stays on the list.
- **Exceptions with a reason.** The brand's owner can say "this purple is fine, it's our partner programme", and the check stops raising it for everyone.
- **Templates.** Turn a finished social post or PowerPoint slide into a template: some parts stay, some text stays word for word, and the rest is filled in within limits, such as a headline of up to 24 characters. After filling one in, Claude checks that nothing else changed.
- **Colleagues can do both** with only the brand skill installed.
- **A deck with mistakes on purpose** (`examples/off-brand-deck.pptx`) to try the check on, and two templates in the example brand.

**Fixed**
- **Sharp pictures on the dashboard.** Finished examples and backgrounds were shown from small previews, so on a high-density screen, small text and thin lines looked blurry and broken. This was the case on every brand's dashboard. Run a refresh to get the sharp ones.
- **A brand whose default is dark now looks dark.** The dashboard always opened in light, whatever the default was. It now opens in the default theme and says which one that is, and brand packs tell Claude to use it when nobody asks for light or dark.
- **Logos and small elements follow the theme.** In dark, the dashboard showed every logo on a white card, even when the brand had the files for dark. Each card now shows the version made for the theme you're looking at. If there isn't one, the logo stays on the background it is made for, and the card says what is missing and offers a prompt to add it. The second logo card shows the other background and the one-colour version.
- **No thin dark line around a logo taken from a PDF.** A PDF stores the picture and its transparency apart, and putting them together could leave a dark line along the edges. The skill now joins them cleanly. "Check me" also notices the line in logos you already have, and a second cause of it: a colour block hidden under another one in an SVG. It never changes your logo.
- **Pictures of SVG logos and elements can now be drawn with Chrome or Chromium,** when the usual tools aren't installed.

**To get this for a brand you already have:** update the skill, open your source pack, and say "Package our brand again". Then share the new version. To make a template, give Claude a finished piece and say "Make this a template".

**Good to know:** a template can't be locked, so anyone can still open the file and edit it. The check recognises your current logo, not every older one.

**Also attached:** `vertigoat-brand-v1.2.0.skill`, the example brand, now with two templates.

## [0.4.0] - 2026-12-29

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Added**
- **Finished examples in your brand pack.** Add posts, covers and slides you're proud of, each with the idea behind it. Claude looks at them before it designs, so a new account or a colleague starts from your best work and not from a blank page. If you have none, the skill draws a starter set for you to choose from.
- **Interesting backgrounds.** Next to the quiet patterns, a pack can now hold drawn scenes for posts, covers and title slides, with a calm area for text. The skill measures the contrast in that area and refuses a scene where text would be hard to read. The drawing code is saved too, so the next subject can be drawn in the same style.
- **Brand elements.** Small details that complete a layout, such as a mark beside the line above a headline, a divider or a marker, each with where it goes and how big it is.
- **Brand packs explain how to get from a brief to a good post:** look at the examples, find the idea, draw it, compare. This helps packs without examples too.
- **An overview picture** in every pack with examples, backgrounds or elements.
- **A clear way to add a second brand.** Say "Add another brand" and it gets its own pack, dashboard and skill, while the first stays as it is. The README, the skill and a button on the dashboard now say so; before, it was one sentence in the install notes.
- **An answer to "where does my data go?"**, in the skill and in a new README section, *Your data*.

**Changed**
- **The coverage grid has two new rows,** elements and examples, so the percentage of an existing brand goes down a little. No tier requires them, so no brand loses its tier.

**Fixed**
- **Brand names in Cyrillic no longer end up with the same skill name.** Every one of them became `brand-brand`, so a second brand replaced the first. Letters are now written in Latin (`Плави воз` becomes `plavi-voz`), and accents no longer leave gaps (`Müller` becomes `muller`, not `m-ller`). A new brand can't take the short name of one kept next to it. Existing brands keep the name they have.
- **Bringing back copies of two brands** no longer means only the newest one is opened. The skill asks which brand to work on.

**To get this for a brand you already have:** update the skill, open your source pack, and say "Add examples, backgrounds and elements to our brand". Then package it again.

**Also attached:** `vertigoat-brand-v1.1.0.skill`, the example brand, now with five finished examples, four scenes and four elements.

## [0.3.6] - 2026-12-24

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Fixed**
- **The dashboard is easier to read.** Titles are in normal letters instead of small capitals.
- **The next steps have more room**, with what is done and what the check found beside them.
- **Light and dark have a real switch** with a sun and a moon, instead of a button that only said "Dark".
- **Ticks use your accent colour** where it is clear enough on the background.
- **Dates read as dates:** "23 Dec 2026" instead of "2026-12-23". Refresh your dashboard to see it.

## [0.3.5] - 2026-12-23

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Changed**
- **Logo variations show the four versions every brand needs.** The dashboard now has a larger panel with the primary logo, secondary logo, brandmark and favicon, each with where to use it and its minimum width. The favicon is shown at 48, 32 and 16px, so you can judge it at the size people see. A missing version comes with a prompt to add it.
- **Versions for dark and one-colour use have their own card** below, next to the backgrounds.
- **Brand packs use the same names.** The logo table in a packaged brand now says which file is the primary logo, secondary logo, brandmark and favicon. Package your brand again to get it. If the brand itself didn't change, its version stays the same.

**Also attached:** `vertigoat-brand-v1.0.0.skill`, the brand pack for the fictional example brand, packaged again with the new logo table. The brand itself didn't change, so its version didn't either.

## [0.3.4] - 2026-12-23

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Changed**
- **Meet Vertigoat, the new example brand.** It replaces ACME Coffee Co. in the example pack, the live demo and the README. Vertigoat is a made-up software company that gets parcels to places vans give up on, and its logo is an ibex whose horn is a mountain road.
- **The example is cleaner.** Check me now shows 1 warning instead of 10. It still reaches Professional at 83%.

**Fixed**
- **The dashboard uses your brand's colours, not mostly white and grey.** This applies to every brand. It follows the 60-30-10 rule: light background first, then your primary colour and its shades (tinted panels, coverage in three depths), then the accent for the coverage number, the goal, waiting proposals and the next step. The number sits in the same kind of box as the call on a build-or-not page. Text stays readable: a colour that would make it hard to read isn't used, and small text on the tinted panels is darker.
- **The brand name no longer appears twice in the dashboard header.** A logo that already spells the name now stands alone; a symbol still sits next to the name.
- **The waiting-proposals banner fits on a phone.**
- Brand packs now tell Claude to use the same 60-30-10 balance on web pages. Refresh your dashboard to see the new look, and package your brand again if you want this guidance in it.

**Also attached:** `vertigoat-brand-v1.0.0.skill`, the brand pack for the example brand, packaged for a team. If you installed `acme-brand` to try things out, you can remove it.

## [0.3.3] - 2026-12-22

**Install**
- **Claude apps:** download `brand-system.skill` below and upload it under Plugins > Add > Upload plugin (or Customize > Skills, if your sidebar still says Customize). If Claude only takes a ZIP, rename the ending to `.zip`.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Fixed**
- **Several brand packs no longer get in each other's way.** Each pack now carries a rule for choosing: the brand you name, then your default, otherwise Claude asks. One output never mixes two brands. Package existing brands again to get this. If the brand itself didn't change, its version stays the same, so ask for a version bump first if you want to tell the two files apart.
- **The handover explains the setup.** You add a pack once, not to every chat; you can keep several; and you can set a default in your Claude instructions or per project. The team guide says the same instead of asking colleagues to switch other brands off.
- **Menu paths match Claude's current Plugins page,** with the older Customize path as the alternative.

**Also attached:** `acme-brand-v0.6.0.skill`, the brand pack for the fictional example brand, packaged again with the new rule. The brand itself didn't change, so its version didn't either.

## [0.3.2] - 2026-12-22

**Install**
- **Claude apps:** download `brand-system.skill` below and add it as a skill, where your Claude settings allow uploading skills.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Fixed**
- **Exported brand packs no longer all have the same name.** A pack now downloads as `acme-brand-v0.6.1.skill` instead of `acme-brand.skill`, so you can see which is the latest and keep older ones.
- **Two different packs no longer share a version.** If the brand changed since you last packaged it and the version didn't, packaging raises the last number and says so.
- **Copies of your working files are told apart too.** The source pack and dashboard download with the version, date and time in the name.

**Changed**
- **Update anything that expects the old file name.** A script or link that points to `<brand>-brand.skill` needs the new name, `<brand>-brand-v<version>.skill`. The skill inside is still called `<brand>-brand`, so a new version is the same skill as before.
- The pack's SKILL.md carries the brand's version in its metadata.

**Also attached:** `acme-brand-v0.6.0.skill`, the brand pack for the fictional example brand.

## [0.3.1] - 2026-12-18

**Install**
- **Claude apps:** download `brand-system.skill` below and add it as a skill, where your Claude settings allow uploading skills.
- **Claude Code:** `claude plugin update brand-system`, or install it with `claude plugin install brand-system --marketplace damjangataric/brand-system`.

**Changed**
- **A fix prompt on every Check me finding.** Each finding in the full list has its own "Copy fix prompt" button, and the card says how many check areas pass.
- **Start sends straight to the chat** when the dashboard is open inside Claude. Elsewhere it still copies the prompt.
- **A clearer first run.** A new chat opens with a short interview: the brand name, just you or a team, the goal, light or dark, then upload what you have.
- **TEAM.md has a quick check:** ask Claude "Which brand skill do you have?" and it should name the pack and its version.
- **New demo GIF** in the README, smaller and quicker to load.

**Fixed**
- The ACME example no longer picks up a local packaging record when the tests run.
- The package-for-team eval now expects a team pack with TEAM.md.
- New evals for the first-run interview and for keeping a warning on purpose.

## [0.3.0] - 2026-12-16

**Install**
- **Claude apps:** download `brand-system.skill` below and add it as a skill, where your Claude settings allow uploading skills.
- **Claude Code:** `claude plugin install brand-system --marketplace damjangataric/brand-system`. Add `--scope project` to turn it on for everyone in a project.

**Added**
- **Interview mode.** The skill guides you with short questions in three forms: upload a file, pick an option (with a recommendation), or answer briefly (with an example). At most three at a time, always with "skip for now". After you upload material, it reviews it with you: contradictions, errors, decisions for your goal, warnings, then extras. Every step ends with the next two or three offered as choices.
- **The dashboard is a hub.** Each next step says why it matters, about how long it takes and what to have ready, with a Start button that copies a ready prompt for the chat. All steps open in one list, each category row has a review-or-change prompt, and the footer says what changed since the last refresh.
- **Keep a warning on purpose.** When your brand book disagrees with a Check me warning, keep it with your reason (`brand_edit.py accept`). It shows as "kept on purpose" instead of coming back. Errors can only be fixed.
- **Team packs.** Packaging asks "just you, or a team?". Team packs include `TEAM.md`, a one-page guide for colleagues: how to check the skill is on, what to ask for, where the logos and backgrounds are, who owns the brand and how updates arrive. A Share card on the dashboard shows when the team's copy is out of date.
- **Sharing guide, rewritten** simplest first (organisation-wide, shared with colleagues, organisation library, individual upload, Claude Code), with how updates reach people and a troubleshooting table.
- **Backgrounds from your own image.** Give it your cover or key visual and it adapts it to each use (title and section slides, document cover, landing page hero, social post and cover, email header). The image goes on one side and fades into a solid colour, and text sits only on that solid area, never on the image. Text baked into a finished cover can be cleaned out, but the original without text works best. Light pages and content slides get a solid background, and a new `solid` style joins the clean options.
- **Install as a Claude Code plugin.** One command installs it, the plugin manager keeps it up to date, and `--scope project` turns it on for a whole team.
- **Live demo on the web.** The four-stage dashboard demo opens in a browser at [damjangataric.github.io/brand-system](https://damjangataric.github.io/brand-system/), with no download needed.
- **Author and licence in the skill.** SKILL.md now carries the licence, author and version, and each generated brand pack names brand-system as its source.
- **Tests and CI.** Regression tests for the bugs fixed in v0.2, run by GitHub Actions on every change, on Python 3.8 and on current Python.
- **Release workflow.** A version tag builds both `.skill` files and drafts the release from this changelog.
- This changelog, and `CITATION.cff` for crediting the project.

**Also attached:** `acme-brand.skill`, the brand pack for the fictional example brand, packaged for a team, so it includes `TEAM.md`.

## [0.2.2] - 2026-12-15

Fixes from the first real-brand trial. No changes to how you set up or score a brand.

**Fixed**
- **Favicon uses the brand's small logo.** It now picks a symbol, then a small logo (a file named mini, icon, mark… or a roughly square mark), and otherwise asks for one. It no longer shrinks the full logo to 16px without asking. Check me points to a small logo when one exists.
- **Check me shows everything.** The dashboard shows the top 3 findings, errors first, then "Show all N, with fixes" opens the full list, grouped by category. Previously it stopped at 5.
- **The dashboard stays up to date.** The new `refresh.py` validates, checks, scores and renders in one call and says what changed. The skill now refreshes the dashboard after every notable change.

## [0.2.1] - 2026-12-14

Polish release. No changes to how you set up or score a brand.

**Changed**
- Dashboard: at the top tier, the legend no longer shows an empty "Needed for" item, and long entries in the Done list are cut to two lines (hover for the full text).
- At the top tier, next steps are labelled "deepens the system" instead of "beyond the next tier".
- The ACME example now reaches Professional at 83%, with 0 check errors. The added parts are imagery style, logo misuse rules, Office font substitutes, an icon set and sizes, and word lists and audiences with example lines.
- New README GIF: one brand growing from 0% to Professional.

## [0.2.0] - 2026-12-14

First public release.

**Added**
- Captures your brand from guidelines PDFs, logo files, Office templates and images, as proposals you confirm
- Builds the system in phases: 8 categories × 3 depths, with Basic / Advanced / Professional tiers on a live dashboard
- Proposes what's missing without redrawing your logo: single-colour and negative versions, lockups from your own symbol and wordmark, favicon set, light and dark themes, subtle brand backgrounds
- Keeps proposals in a draft until you say yes, and reminds you what accepting them unlocks
- "Check me": contrast in light and dark, fonts and licences, logo legibility, background readability
- Packages everything as a `<brand>-brand` skill your team can install

[0.3.0]: https://github.com/damjangataric/brand-system/compare/v0.2.2...HEAD
[0.2.2]: https://github.com/damjangataric/brand-system/compare/v0.2.1...v0.2.2
[0.2.1]: https://github.com/damjangataric/brand-system/compare/v0.2.0...v0.2.1
[0.2.0]: https://github.com/damjangataric/brand-system/releases/tag/v0.2.0
