#!/usr/bin/env python3
""""Check me": audit a brand pack's design system for gaps and conflicts.

It checks the system itself, not finished artifacts: contrast of colour roles in every theme,
font fallbacks and licences, logo files, icon rules, voice word lists and the spacing scale.

Usage:  python check_system.py <pack_dir> [--json]
Exit code 0 = no errors (warnings allowed), 1 = errors.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import GENERIC_FAMILIES, BrandError, contrast, load_pack, resolve  # noqa: E402

# (foreground role, background role, minimum ratio, why)
CONTRAST_PAIRS = [
    ("text", "background", 4.5, "body text"),
    ("text", "surface", 4.5, "body text on cards"),
    ("text-muted", "background", 4.5, "secondary text"),
    ("on-primary", "primary", 4.5, "text on primary buttons and bands"),
    ("primary", "background", 3.0, "primary as a UI colour"),
    ("accent", "background", 3.0, "accent as a UI colour"),
    ("accent", "surface", 3.0, "accent on cards and panels"),
]


def issue(sev, category, check, text, fix=None):
    d = {"severity": sev, "category": category, "check": check, "text": text}
    if fix:
        d["fix"] = fix
    return d


def check_contrast(p):
    out = []
    for tname, flat in p.themes.items():
        if not any(k.startswith("color.role.") for k in flat):
            continue
        for fg, bg, need, why in CONTRAST_PAIRS:
            try:
                a, b = p.color(f"color.role.{fg}", tname), p.color(f"color.role.{bg}", tname)
            except BrandError:
                continue  # missing roles are a coverage gap, not a contrast failure
            r = contrast(a, b)
            if r < need:
                out.append(issue("error", "colour", "contrast",
                                 f"{tname}: {fg} on {bg} is {r:.2f}:1, needs {need}:1 for {why}",
                                 f"Darken/lighten {fg} or {bg} in the {tname} theme"))
            elif fg == "accent" and r < 4.5:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: accent on background is {r:.2f}:1. Fine for icons, borders and large text; not for body text",
                                 "Add an apply note: never set body text in accent"))
        # Faint dividers: fine when decorative, a problem when a border is the only thing marking a control.
        try:
            r = contrast(p.color("color.role.border", tname), p.color("color.role.background", tname))
            if r < 1.3:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: border on background is {r:.2f}:1, so dividers will barely show. Fine for decoration; inputs and buttons need 3:1 outlines",
                                 "Use a darker neutral step for borders that mark controls"))
        except BrandError:
            pass
        # Brand colours people will be tempted to use as text
        try:
            bg = p.color("color.role.background", tname)
        except BrandError:
            continue
        try:
            reported = {p.color("color.role.accent", tname)}
        except BrandError:
            reported = set()
        for path in [k for k in flat if k.startswith("color.brand.")]:
            try:
                h = p.color(path, tname)
            except BrandError:
                continue
            if h in reported:
                continue
            reported.add(h)
            r = contrast(h, bg)
            if 3.0 <= r < 4.5:
                out.append(issue("warning", "colour", "contrast",
                                 f"{tname}: {path.split('.')[-1]} on background is {r:.2f}:1. Use it for large text, icons and fills, not body text"))
    return out


def check_font_fallbacks(p):
    out = []
    fams = {k: v for k, v in p.base.items() if k.startswith("font.family.")}
    for path, tok in fams.items():
        val = tok["$value"]
        stack = val if isinstance(val, list) else [val]
        if len(stack) < 2:
            out.append(issue("error", "typography", "font_fallbacks", f"{path} has no fallback font",
                             "Add at least one widely installed font and a generic family"))
        elif stack[-1] not in GENERIC_FAMILIES:
            out.append(issue("warning", "typography", "font_fallbacks",
                             f"{path} does not end with a generic family (e.g. sans-serif)"))
    return out


def check_fonts(p):
    out = []
    declared = {f["family"]: f for f in p.m("typography.fonts", [])}
    subs = p.m("typography.substitutions", {}) or {}
    for path, tok in p.base.items():
        if not path.startswith("font.family."):
            continue
        val = tok["$value"]
        first = (val if isinstance(val, list) else [val])[0]
        if first in GENERIC_FAMILIES or first.startswith("-") or first == "system-ui":
            continue
        f = declared.get(first)
        if not f:
            out.append(issue("warning", "typography", "fonts", f"'{first}' is used in {path} but not declared in typography.fonts",
                             "Declare where the font comes from and its licence"))
            continue
        if not f.get("license"):
            out.append(issue("warning", "typography", "fonts", f"'{first}' has no licence noted"))
        if f.get("source") in ("commercial", "adobe-fonts"):
            for fmt in ("slides", "documents"):
                if first not in (subs.get(fmt) or {}):
                    out.append(issue("error", "typography", "fonts",
                                     f"'{first}' is {f['source']} and has no substitute for {fmt}",
                                     f"Add typography.substitutions.{fmt}.{first}"))
    return out


def check_logo(p):
    out = []
    for key in ("primary", "mono", "inverse", "mark"):
        f = p.m(f"logo.{key}.file")
        if not f:
            continue
        path = p.path(f)
        if not os.path.exists(path):
            out.append(issue("error", "logo", "logo", f"logo.{key} file is missing: {f}"))
            continue
        if not f.lower().endswith(".svg"):
            out.append(issue("warning", "logo", "logo", f"logo.{key} is not SVG ({os.path.basename(f)}); it will blur when scaled",
                             "Provide an SVG export"))
            continue
        with open(path, encoding="utf-8", errors="ignore") as fh:
            svg = fh.read()
        if re.search(r"<text[\s>]", svg):
            out.append(issue("warning", "logo", "logo", f"logo.{key} contains live text; it renders in whatever font the viewer has",
                             "Convert text to outlines in the source file"))
        texts = re.findall(r"<text[^>]*font-size=\"([\d.]+)\"", svg)
        vb = re.search(r"viewBox=\"[\d.\s-]+?\s([\d.]+)\s[\d.]+\"", svg)
        ms = p.m("logo.minSize")
        if texts and vb and ms and ms.get("unit") == "px" and ms.get("appliesTo", "primary") == key:
            smallest = min(float(t) for t in texts) * ms["value"] / float(vb.group(1))
            if smallest < 6:
                out.append(issue("warning", "logo", "logo",
                                 f"logo.{key}: at the {ms['value']}px minimum size its smallest text renders at about {smallest:.1f}px, too small to read",
                                 "Raise the minimum size or add a lockup without the small text"))
        if re.search(r"<image[\s>]", svg):
            out.append(issue("warning", "logo", "logo", f"logo.{key} embeds a raster image inside the SVG"))
    if p.m("logo.primary.file") and not (p.m("logo.inverse.file") or p.m("logo.mono.file")):
        out.append(issue("warning", "logo", "logo", "No version of the logo for dark backgrounds",
                         "Add an inverse or mono logo"))
    return out


def check_iconography(p):
    out = []
    style = p.m("iconography.style")
    if style == "line" and not p.m("iconography.strokeWidth"):
        out.append(issue("error", "iconography", "iconography", "Line icons need a stroke width"))
    if p.m("iconography.source.type") == "folder":
        path = p.m("iconography.source.path")
        if not path or not os.path.isdir(p.path(path)):
            out.append(issue("error", "iconography", "iconography", "Icon folder is declared but not found"))
    return out


def check_voice(p):
    out = []
    use = {w.lower() for w in p.m("voice.wordList.use", []) or []}
    avoid = {w.lower() for w in p.m("voice.wordList.avoid", []) or []}
    both = sorted(use & avoid)
    if both:
        out.append(issue("error", "voice", "voice", f"Words in both 'use' and 'avoid': {', '.join(both)}"))
    examples = p.m("voice.examples", []) or []
    covered = {e.get("audience") for e in examples}
    for a in p.m("voice.audiences", []) or []:
        if a["name"] not in covered:
            out.append(issue("warning", "voice", "voice", f"No example line for audience '{a['name']}'"))
    return out


def check_spacing(p):
    out = []
    try:
        base = resolve(p.base, "spacing.base")["value"]
    except (BrandError, KeyError, TypeError):
        return out
    step = base / 2
    for path, tok in p.base.items():
        if path.startswith("spacing.") and path != "spacing.base":
            try:
                v = resolve(p.base, path)["value"]
            except (BrandError, KeyError, TypeError):
                continue
            if step and (v / step) != int(v / step):
                out.append(issue("warning", "layout", "spacing", f"{path} = {v} is off the {base}px grid"))
    return out


CHECKS = {
    "contrast": check_contrast,
    "font_fallbacks": check_font_fallbacks,
    "fonts": check_fonts,
    "logo": check_logo,
    "iconography": check_iconography,
    "voice": check_voice,
    "spacing": check_spacing,
}


def run_checks(pack):
    results = {}
    for name, fn in CHECKS.items():
        try:
            results[name] = fn(pack)
        except BrandError as e:
            results[name] = [issue("error", "system", name, str(e))]
    return results


def main():
    ap = argparse.ArgumentParser(description="Check a brand pack's design system")
    ap.add_argument("pack")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    pack = load_pack(a.pack)
    results = run_checks(pack)
    issues = [i for v in results.values() for i in v]
    errors = [i for i in issues if i["severity"] == "error"]
    if a.json:
        print(json.dumps({"brand": pack.name, "errors": len(errors), "issues": issues}, indent=2))
    else:
        print(f"Check me: {pack.name}")
        if not issues:
            print("  No issues.")
        for i in issues:
            print(f"  {i['severity'].upper():7s} [{i['category']}] {i['text']}" + (f"\n          fix: {i['fix']}" if i.get("fix") else ""))
        print(f"{len(errors)} error(s), {len(issues) - len(errors)} warning(s)")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
