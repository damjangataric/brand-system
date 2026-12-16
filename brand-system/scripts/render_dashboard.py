#!/usr/bin/env python3
"""Render the coverage dashboard for a brand pack as one self-contained HTML file.

The dashboard starts in a neutral default theme and switches to the brand piece by piece:
colours once colour is Defined, fonts once typography is Defined, the logo once a logo exists.

Usage:  python render_dashboard.py <pack_dir> [-o dashboard.html]
"""
import argparse
import base64
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (SKILL_DIR, BrandError, contrast, find_variant, font_stack, load_default,  # noqa: E402
                      load_pack, logo_variants, primary_logo, resolve, to_hex)
from score_coverage import score  # noqa: E402

TEMPLATE = os.path.join(SKILL_DIR, "assets", "dashboard.html")
ROLES = {"--bg": "background", "--surface": "surface", "--text": "text", "--muted": "text-muted",
         "--primary": "primary", "--on-primary": "on-primary", "--accent": "accent", "--border": "border"}
FONTSOURCE = "https://cdn.jsdelivr.net/npm/@fontsource/{slug}@5/{w}.css"


def role_vars(pack, theme):
    return {var: pack.color(f"color.role.{role}", theme) for var, role in ROLES.items()}


def best_on(bg):
    return "#FFFFFF" if contrast("#FFFFFF", bg) >= contrast("#111111", bg) else "#111111"


def theme_vars(pack, default, state):
    depth = {c["id"]: c["depth"] for c in state["categories"]}
    base = role_vars(default, None)
    themes = {}
    if depth["colour"] >= 2:
        for t in pack.themes:
            try:
                themes[t] = role_vars(pack, t)
            except BrandError:
                themes[t] = dict(base)
    elif depth["colour"] == 1:
        brand = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
        v = dict(base)
        v["--primary"] = brand[0]
        v["--on-primary"] = best_on(brand[0])
        accent = next((h for h in brand[1:] if contrast(h, v["--bg"]) >= 3), brand[0])
        v["--accent"] = accent
        themes["light"] = v
    else:
        themes["light"] = base

    # fonts
    fam = {p.split(".")[-1]: resolve(pack.base, p) for p in pack.base if p.startswith("font.family.")}
    dfam = {p.split(".")[-1]: resolve(default.base, p) for p in default.base if p.startswith("font.family.")}
    if depth["typography"] >= 1 and fam:
        first = next(iter(fam.values()))
        heading, body = fam.get("heading", fam.get("body", first)), fam.get("body", fam.get("heading", first))
    else:
        heading, body = dfam["heading"], dfam["body"]

    radius = "8px"
    for key in ("radius.md", "radius.sm"):
        if key in pack.base:
            r = resolve(pack.base, key)
            radius = f"{r['value']}{r['unit']}"
            break
    for v in themes.values():
        v["--font-heading"] = font_stack(heading)
        v["--font-body"] = font_stack(body)
        v["--radius"] = radius
    return themes, heading, body


def font_links(pack, heading, body):
    wanted = {(heading if isinstance(heading, list) else [heading])[0], (body if isinstance(body, list) else [body])[0]}
    links = []
    for f in pack.m("typography.fonts", []) or []:
        if f["family"] in wanted and f.get("source") == "google-fonts":
            slug = f["family"].lower().replace(" ", "-")
            links += [f'<link rel="stylesheet" href="{FONTSOURCE.format(slug=slug, w=w)}">' for w in (400, 600, 700)]
    return "\n".join(links)


def data_uri(path):
    ext = os.path.splitext(path)[1].lower()
    mime = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}.get(ext)
    if not mime or not os.path.exists(path):
        return None
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def thumb_uri(path, width=480):
    """Small PNG data URI for a large background image (keeps the dashboard light). Falls back to the file itself."""
    if path.lower().endswith(".png"):
        try:
            import io
            from PIL import Image
            im = Image.open(path)
            im.thumbnail((width, width))
            buf = io.BytesIO()
            im.save(buf, "PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        except ImportError:
            pass
    return data_uri(path)


def render(pack_dir, out=None, changed=None):
    pack = load_pack(pack_dir)
    default = load_default()
    state = score(pack)
    state["changed"] = changed
    state["share"] = pack.m("sharing")
    themes, heading, body = theme_vars(pack, default, state)

    # Header logo: symbol if there is one (the name sits next to it), else the primary; negative versions in dark.
    logos = {}
    if logo_variants(pack):
        light = find_variant(pack, layout="symbol", colour="full") or primary_logo(pack)
        dark = find_variant(pack, layout="symbol", colour="negative") or find_variant(pack, colour="negative") \
            or find_variant(pack, background="dark")
        logos["light"] = data_uri(pack.path(light["file"]))
        if dark:
            logos["dark"] = data_uri(pack.path(dark["file"]))
    logos = {k: v for k, v in logos.items() if v}

    # Variation slots, shown on the background each is made for
    first = next(iter(themes.values()))
    dark_vars = themes.get("dark") or {}
    tile = {"light": first["--bg"], "dark": dark_vars.get("--bg", "#1E1E1E"), "any": first["--surface"]}
    def slot(label, v):
        if not v:
            return {"label": label}
        return {"label": label, "src": data_uri(pack.path(v["file"])), "bg": tile.get(v.get("background", "light"), tile["light"]),
                "proposed": bool(v.get("generated"))}
    slots = [slot("Horizontal", find_variant(pack, layout="horizontal", colour="full")),
             slot("Vertical", find_variant(pack, layout="vertical")),
             slot("Symbol", find_variant(pack, layout="symbol")),
             slot("Single colour", find_variant(pack, colour="mono")),
             slot("Negative", find_variant(pack, colour="negative") or find_variant(pack, background="dark"))]
    fav = pack.m("logo.favicon") or {}
    slots.append({"label": "Favicon", "src": data_uri(pack.path(fav["svg"])), "bg": tile["any"]} if fav.get("svg") else {"label": "Favicon"})

    bgs = []
    for theme in ("light", "dark"):
        b = next((x for x in pack.m("backgrounds.items", []) or [] if x.get("theme") == theme and x.get("size") == "1920x1080"), None) \
            or next((x for x in pack.m("backgrounds.items", []) or [] if x.get("theme") == theme), None)
        if b:
            bgs.append({"theme": theme, "style": b.get("style", ""), "src": thumb_uri(pack.path(b["file"]))})

    state["swatches"] = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
    if state["theme"]["typography"] == "brand":
        h0 = (heading if isinstance(heading, list) else [heading])[0]
        b0 = (body if isinstance(body, list) else [body])[0]
        state["fontsLabel"] = f"{h0} for headings · {b0} for body" if h0 != b0 else f"{h0} for everything"

    first = next(iter(themes.values()))
    css = "\n".join(f"  {k}: {v};" for k, v in first.items())
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    html = (html.replace("__TITLE__", f"{pack.name} · design system")
                .replace("<!--__FONTS__-->", font_links(pack, heading, body))
                .replace("/*__CSS_VARS__*/", css)
                .replace("/*__STATE__*/null", safe(state))
                .replace("/*__THEMES__*/{}", safe(themes))
                .replace("/*__LOGOS__*/{}", safe(logos))
                .replace("/*__SLOTS__*/[]", safe(slots))
                .replace("/*__BGS__*/[]", safe(bgs)))
    out = out or os.path.join(pack.root, "dashboard.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out, state


def main():
    ap = argparse.ArgumentParser(description="Render the brand dashboard")
    ap.add_argument("pack")
    ap.add_argument("-o", "--out")
    ap.add_argument("--changed", help="one line on what changed since the last refresh (refresh.py passes it)")
    a = ap.parse_args()
    out, state = render(a.pack, a.out, a.changed)
    tier = state["tier"]["label"] if state["tier"] else "no tier yet"
    print(f"{out}  ({tier}, {state['progress']['percent']}% covered)")


if __name__ == "__main__":
    main()
