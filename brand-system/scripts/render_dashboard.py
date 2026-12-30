#!/usr/bin/env python3
"""Render the coverage dashboard for a brand pack as one self-contained HTML file.

The dashboard starts in a neutral default theme and switches to the brand piece by piece:
colours once colour is Defined, fonts once typography is Defined, the logo once a logo exists.

Usage:  python render_dashboard.py <pack_dir> [-o dashboard.html]
"""
import argparse
import base64
import colorsys
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import (SKILL_DIR, BrandError, contrast, find_variant, font_stack, imagery_examples, load_default,  # noqa: E402
                      load_pack, logo_roles, logo_variants, made_for, primary_logo, resolve, to_hex, variant_on)
from score_coverage import score  # noqa: E402

TEMPLATE = os.path.join(SKILL_DIR, "assets", "dashboard.html")
ROLES = {"--bg": "background", "--surface": "surface", "--text": "text", "--muted": "text-muted",
         "--primary": "primary", "--on-primary": "on-primary", "--accent": "accent", "--border": "border"}
FONTSOURCE = "https://cdn.jsdelivr.net/npm/@fontsource/{slug}@5/{w}.css"


def role_vars(pack, theme):
    return {var: pack.color(f"color.role.{role}", theme) for var, role in ROLES.items()}


def best_on(bg):
    return "#FFFFFF" if contrast("#FFFFFF", bg) >= contrast("#111111", bg) else "#111111"


def mix(a, b, share):
    """`share` of colour a, the rest colour b."""
    pa, pb = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (a, b))
    return "#" + "".join(f"{round(x * share + y * (1 - share)):02X}" for x, y in zip(pa, pb))


def same_family(a, b):
    """True when two colours are shades of one hue, such as navy and pale blue."""
    (ha, _, sa), (hb, _, sb) = (colorsys.rgb_to_hls(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))) for c in (a, b))
    return min(sa, sb) > .15 and min(abs(ha - hb), 1 - abs(ha - hb)) < 30 / 360


def colourful(h):
    return colorsys.rgb_to_hsv(*(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)))[1] > .3


def supporting_vars(v, brand, accents, branded):
    """The colours that give a theme its 60-30-10 balance: background, then shades of the primary, then the accent.

    Brand colours in the primary's hue are used for the shades where the brand has them, else they are mixed.
    A shade of the accent is never one of them: with a brown primary and an orange accent the two would look alike.
    A colour is only used where the text on it stays readable; otherwise the theme's own surface or primary is kept.
    """
    primary, surface = v["--primary"], v["--surface"]
    family = [h for h in brand if h != primary and same_family(h, primary) and not same_family(h, v["--accent"])]
    dark = contrast("#FFFFFF", v["--bg"]) > contrast("#000000", v["--bg"])

    def readable(bg):
        return contrast(v["--bg"], bg) >= 1.15 and contrast(v["--text"], bg) >= 7 and contrast(v["--muted"], bg) >= 4.5

    tints = family + [mix(primary, surface, share) for share in (.12, .08)]
    v["--tint"] = next((h for h in tints if readable(h)), surface) if branded and not dark else surface
    # Quiet text and lines that sit on the tint: 7:1 for the text, and lines you can see
    v["--muted-on-tint"] = next((c for c in (mix(v["--text"], v["--muted"], s) for s in (0, .25, .5, .75)) if contrast(c, v["--tint"]) >= 7), v["--text"])
    v["--line-on-tint"] = next((c for c in (mix(ink, v["--tint"], s) for ink in (primary, v["--text"]) for s in (.25, .35, .45)) if contrast(c, v["--tint"]) >= 1.6), v["--muted"])
    mid = next((h for h in family if 3 <= contrast(h, surface) < contrast(primary, surface)), mix(primary, surface, .68))
    v["--shade-1"], v["--shade-2"], v["--shade-3"] = mix(mid, surface, .6), mid, primary
    # The coverage number sits in a box like the call on a decision page: the accent on the primary colour, or light or
    # dark text where the accent is hard to read there. In a dark theme the primary is light, so the page colour is used.
    badge = v["--bg"] if dark else primary
    v["--badge"] = badge
    v["--on-badge"] = max((v["--on-primary"], v["--text"], "#FFFFFF", "#111111"), key=lambda c: contrast(c, badge))
    v["--badge-ink"] = next((h for h in accents if contrast(h, badge) >= 4.5), v["--on-badge"])
    # Progress bars: the filled part has to stand out from the panel and from the unfilled part
    v["--bar"] = primary if contrast(primary, v["--line-on-tint"]) >= 3 else v["--text"]
    # A tick is a small sign: in the accent where that is clear enough on its background, else in the text colour
    for name, bg in (("--tick", v["--bg"]), ("--tick-on-tint", v["--tint"])):
        v[name] = next((h for h in accents if contrast(h, bg) >= 3), v["--text"]) if branded else v["--text"]
    # The one thing to do next, as an accent fill
    fills = [(h, max((v["--text"], v["--bg"]), key=lambda c: contrast(c, h))) for h in accents] if branded else []
    v["--action"], v["--on-action"] = next(((h, t) for h, t in fills if contrast(h, primary) >= 1.5 and contrast(t, h) >= 4.5),
                                           (primary, v["--on-primary"]))


def theme_vars(pack, default, state):
    depth = {c["id"]: c["depth"] for c in state["categories"]}
    base = role_vars(default, None)
    brand = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
    themes = {}
    if depth["colour"] >= 2:
        for t in pack.themes:
            try:
                themes[t] = role_vars(pack, t)
            except BrandError:
                themes[t] = dict(base)
    elif depth["colour"] == 1:
        v = dict(base)
        v["--primary"] = brand[0]
        v["--on-primary"] = best_on(brand[0])
        usable = [h for h in brand[1:] if contrast(h, v["--bg"]) >= 3]
        accent = next((h for h in usable if not same_family(h, brand[0])), (usable or brand)[0])
        v["--accent"] = accent
        themes["light"] = v
    else:
        themes["light"] = base

    # A brand often has a bright accent for dark areas and a deeper one for light pages: the bright one goes on fills.
    accents = [themes[t]["--accent"] for t in ("dark", "light") if t in themes]
    if depth["colour"] == 1:
        accents = [h for h in brand[1:] if not same_family(h, brand[0]) and colourful(h)] + accents
    for v in themes.values():
        supporting_vars(v, brand, accents, depth["colour"] >= 1)
        if depth["colour"] == 1:  # no neutrals of its own yet: tie cards and lines to the brand instead of plain grey
            v["--surface"], v["--border"] = mix(v["--tint"], "#FFFFFF", .25), mix(v["--primary"], v["--tint"], .06)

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


def thumb_uri(path, height=560, lossless_max=150_000):
    """A picture for the dashboard, as a data URI: sharp on a high-density screen, and no bigger than it has to be.

    The dashboard shows pictures up to 260px high, so 560 pixels cover a screen with two pixels per point.
    The width follows, because a wide picture is shown as wide as its shape asks for. The original file is used
    where it is the smaller one, and always when Pillow is missing.
    """
    original = data_uri(path)
    if not original or path.lower().endswith(".svg"):
        return original
    try:
        import io
        from PIL import Image, ImageOps, features
    except ImportError:
        return original
    im = ImageOps.exif_transpose(Image.open(path))
    icc = im.info.get("icc_profile")
    # A picture with a colour table has to become full colour first: Pillow can't blend table entries, so shrinking
    # one drops whole pixels, and thin lines and small text break up.
    if im.mode not in ("RGB", "RGBA"):
        im = im.convert("RGBA" if "A" in im.mode or "transparency" in im.info else "RGB")
    im.thumbnail((height * 4, height), Image.LANCZOS)

    def encoded(kind, **options):
        buf = io.BytesIO()
        im.save(buf, kind.upper(), **({"icc_profile": icc} if icc else {}), **options)
        return buf.getvalue(), kind
    if features.check("webp"):
        data, kind = encoded("webp", lossless=True)
        if len(data) > lossless_max:   # a photo
            data, kind = encoded("webp", quality=90)
    else:
        data, kind = encoded("png")
    small = f"data:image/{kind};base64," + base64.b64encode(data).decode()
    return min(small, original, key=len)


MOST_PICTURES = 12   # the page is one file that has to open quickly; it says when there are more


def words(name):
    return re.sub(r"[-_\s]+", " ", name).strip().capitalize()


def wide(b):
    w, h = (int(n) for n in (b.get("size") or "1x1").split("x"))
    return w / h


def background_name(pack, b):
    """(name, whether it is a colour of the brand). The name the owner would use: the scene's own, or the colour's when it is filled with one."""
    colours = {to_hex(resolve(pack.base, p)): p.split(".")[-1] for p in reversed(list(pack.base)) if p.startswith("color.brand.")}
    base = (b.get("colors") or {}).get("base", "").upper()
    style = b.get("style") or "custom"
    try:
        page = pack.color("color.role.background", b["theme"])
    except (BrandError, KeyError):
        page = None
    name = re.sub(r"-?\d+x\d+", "", b["id"])
    for use in ("slide-title", "slide-section", "slide-content", "doc-cover", "web-hero", "social-post", "social-cover", "email-header", "letterhead"):
        name = name.replace(use, "")
    name = "-".join(w for w in name.split("-") if w and w not in pack.themes)
    if name in ("", style, "image", "custom") and base in colours and base != page and style not in ("scene", "image"):
        return words(colours[base]), True
    if style == "solid" and name in ("", "solid"):
        return "Plain", False
    return words(name or style), False


def favicon_has_plate(pack, favicon):
    """True when the favicon brings its own background, as the ones from logo_tools.py do, so it works on any tab."""
    try:
        with open(pack.path(favicon["svg"]), encoding="utf-8") as fh:
            head = fh.read(4000)
    except (OSError, UnicodeDecodeError):
        return False
    return bool(re.search(r'<svg[^>]*viewBox="0 0 ([\d.]+) ([\d.]+)"[^>]*>\s*<rect width="\1" height="\2"[^>]*fill="#', head))


def render(pack_dir, out=None, changed=None):
    pack = load_pack(pack_dir)
    default = load_default()
    state = score(pack)
    state["changed"] = changed
    state["share"] = pack.m("sharing")
    themes, heading, body = theme_vars(pack, default, state)

    # The page opens in the brand's default theme, the same one Claude uses when nobody asks for light or dark
    wanted = pack.m("tokens.defaultTheme")
    state["defaultTheme"] = wanted if wanted in themes else next(iter(themes))

    # What each theme's page looks like behind a logo. A brand with one theme still has logos for the other background.
    kinds = {t: "dark" if best_on(v["--bg"]) == "#FFFFFF" else "light" for t, v in themes.items()}
    tile = {"light": {"--bg": "#FFFFFF", "--muted": "#595959"}, "dark": {"--bg": "#1E1E1E", "--muted": "#B0B0B0"}}
    for t in reversed(list(themes)):
        tile[kinds[t]] = themes[t]
    other = {"light": "dark", "dark": "light"}

    pics = {}   # each file once, however many places show it

    def pic(rel):
        uri = data_uri(pack.path(rel))
        if uri:
            pics[rel] = uri
        return rel if uri else None

    def slot(label, v, kind):
        """A logo on the background of `kind`, or on the one it is made for when it isn't made for this one."""
        if not v:
            return {"label": label}
        on = kind if made_for(v) == "any" else made_for(v)
        return {"label": label, "src": pic(v["file"]), "bg": tile[on]["--bg"], "proposed": bool(v.get("generated")),
                **({"missing": kind} if on != kind else {})}

    # Header logo: symbol if there is one (the name sits next to it), else the primary, in the version made for the page.
    # A logo that already spells the name stands alone, so the name isn't there twice.
    logos, primary = {}, primary_logo(pack)
    if primary:
        state["logoHasName"] = {}
        for t in themes:
            v = variant_on(pack, "symbol", kinds[t], find_variant(pack, layout="symbol", colour="full")) \
                or variant_on(pack, primary["layout"], kinds[t], primary) or find_variant(pack, layout="symbol", colour="full") or primary
            logos[t] = slot("", v, kinds[t])
            state["logoHasName"][t] = v.get("layout") != "symbol"
        logos = {t: x for t, x in logos.items() if x["src"]}

    # The four versions every brand needs (primary, secondary, brandmark, favicon), in the version for each theme, then the
    # versions for the other background and for one colour, so nothing is there twice
    roles = [{"role": r["role"], "label": r["label"], "use": r["use"], "on": {}} for r in logo_roles(pack)]
    slots = {}
    for t, kind in kinds.items():
        for item, r in zip(roles, logo_roles(pack)):
            v = r["variant"]
            if not v:
                item["on"][t] = {}
            elif r["role"] == "favicon":
                on = kind if favicon_has_plate(pack, v) else made_for(next((x for x in logo_variants(pack) if x["id"] == v.get("source")), {}))
                on = kind if on == "any" else on
                item["on"][t] = {"src": pic(v["svg"]), "bg": tile[on]["--bg"], "ink": tile[on]["--muted"], **({"missing": kind} if on != kind else {})}
            else:
                v = variant_on(pack, v["layout"], kind, v) or v
                item["on"][t] = slot(r["label"], v, kind)
                size = v.get("minSize") or r["variant"].get("minSize") or (pack.m("logo.minSize") if r["role"] == "primary" else None)
                if size:
                    item["on"][t]["min"] = f"{size['value']:g}{size['unit']}"
        o = other[kind]
        full = primary and (variant_on(pack, primary["layout"], o, primary)
                            or next((v for lay in ("horizontal", "vertical", "wordmark", "symbol") for v in [variant_on(pack, lay, o)] if v), None))
        small = variant_on(pack, "symbol", o, find_variant(pack, layout="symbol", colour="full"))
        mono = find_variant(pack, colour="mono", background=kind) or find_variant(pack, colour="mono")
        slots[t] = {"for": o, "items": [slot(f"On {o}", full, o), slot(f"Small, on {o}", small if small is not full else None, o),
                                        slot("Single colour", mono, made_for(mono) if mono and made_for(mono) != "any" else "light")]}

    # Each background once, whatever sizes it comes in, the scenes and the brand's own image first
    designs = {}
    for x in pack.m("backgrounds.items", []) or []:
        designs.setdefault((x["theme"], background_name(pack, x)), []).append(x)
    order = sorted(designs, key=lambda k: designs[k][0].get("style") not in ("scene", "image"))
    first = [next(k for k in order if k[0] == t) for t in themes if any(k[0] == t for k in order)]   # every theme has one in view
    order = first + [k for k in order if k not in first]
    bgs = []
    for theme, name in order[:MOST_PICTURES]:
        b = max(designs[theme, name], key=lambda x: (x.get("size") == "1920x1080", wide(x)))
        bgs.append({"theme": theme, "label": name[0], "own": name[1], "src": thumb_uri(pack.path(b["file"]))})
    state["moreBackgrounds"] = max(0, len(order) - MOST_PICTURES)

    # Finished examples, example images and brand elements: what a new account gets to look at
    show = {"examples": [{"src": thumb_uri(pack.path(e["file"])), "type": e["type"], "idea": e["idea"], "proposed": bool(e.get("generated"))}
                         for e in (pack.m("examples.items", []) or [])[:MOST_PICTURES]], "elements": [],
            "imagery": [{"src": thumb_uri(pack.path(e["file"])), "label": words(re.sub(r"-?\d+x\d+$", "", os.path.splitext(os.path.basename(e["file"]))[0])), "take": e.get("take", "")}
                        for e in imagery_examples(pack)[:MOST_PICTURES]]}
    show["more"] = {k: max(0, len(have) - MOST_PICTURES) for k, have in
                    (("examples", pack.m("examples.items", []) or []), ("imagery", imagery_examples(pack)), ("elements", pack.m("elements.items", []) or []))}
    for e in (pack.m("elements.items", []) or [])[:MOST_PICTURES]:
        on = {}
        for t, kind in kinds.items():
            made = next((k for k in (kind, "any", other[kind]) if k in e["files"]), next(iter(e["files"])))
            on[t] = {"src": pic(e["files"][made]), "bg": tile[made if made in tile else kind]["--bg"]}
        show["elements"].append({"on": on, "label": words(e["id"]), "use": e["use"], "proposed": bool(e.get("generated"))})

    state["swatches"] = [to_hex(resolve(pack.base, p)) for p in pack.base if p.startswith("color.brand.")]
    if state["theme"]["typography"] == "brand":
        h0 = (heading if isinstance(heading, list) else [heading])[0]
        b0 = (body if isinstance(body, list) else [body])[0]
        state["fontsLabel"] = f"{h0} for headings · {b0} for body" if h0 != b0 else f"{h0} for everything"

    css = "\n".join(f"  {k}: {v};" for k, v in themes[state["defaultTheme"]].items())
    safe = lambda o: json.dumps(o, ensure_ascii=False).replace("</", "<\\/")
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    html = (html.replace("__TITLE__", f"{pack.name} · design system")
                .replace("<!--__FONTS__-->", font_links(pack, heading, body))
                .replace("/*__CSS_VARS__*/", css)
                .replace("/*__STATE__*/null", safe(state))
                .replace("/*__THEMES__*/{}", safe(themes))
                .replace("/*__LOGOS__*/{}", safe(logos))
                .replace("/*__ROLES__*/[]", safe(roles))
                .replace("/*__SLOTS__*/{}", safe(slots))
                .replace("/*__PICS__*/{}", safe(pics))
                .replace("/*__BGS__*/[]", safe(bgs))
                .replace("/*__SHOW__*/{}", safe(show)))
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
