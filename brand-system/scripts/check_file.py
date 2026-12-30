#!/usr/bin/env python3
"""Is this file on brand? Check a finished PowerPoint, Word, web page, PDF or image against the brand, and make a corrected copy.

  check_file.py <file>                                 list what is off: must fix, worth a look, and what is fine
  check_file.py <file> --fix all                       save a corrected copy next to it (deck.pptx -> deck-v2.pptx)
  check_file.py <file> --fix 3fa2c1,88be01             only these findings
  check_file.py <file> --fix all --use 3fa2c1=#B84300  use another colour or font than the suggestion
  check_file.py <file> --skip 88be01                   leave a finding out (this time only)

Add --brand <folder> to name the brand pack; without it, the pack this script lies in is used. --json gives data, -o names the copy.
The original file is never changed. Nothing is sent anywhere, and web pages are opened without internet.
Exit code 0 = nothing that must be fixed, 1 = something must be fixed, 2 = the file can't be checked.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logo_marks  # noqa: E402
from brandlib import GENERIC_FAMILIES, BrandError, contrast, find_variant, hex_to_rgb, load_pack, logo_variants, resolve, to_hex  # noqa: E402
from read_office import WORD_SLOTS, modify, read_docx, read_pptx  # noqa: E402
from read_web import colour_spots, font_spots, read_html, read_image, read_pdf  # noqa: E402

READERS = {".pptx": read_pptx, ".potx": read_pptx, ".docx": read_docx, ".dotx": read_docx, ".html": read_html, ".htm": read_html,
           ".pdf": read_pdf, ".png": read_image, ".jpg": read_image, ".jpeg": read_image, ".webp": read_image, ".svg": read_image}
OLD = {".ppt": "PowerPoint (.pptx)", ".doc": "Word (.docx)", ".key": "PowerPoint (.pptx)", ".pages": "Word (.docx)", ".odp": "PowerPoint (.pptx)", ".odt": "Word (.docx)"}
WEIGHTS = r"(?:thin|hairline|extra ?light|ultra ?light|light|book|regular|normal|roman|medium|semi ?bold|demi ?bold|demi|bold|extra ?bold|ultra ?bold|heavy|italic|oblique|condensed|expanded|variable|vf|mt|ps|text|display)"
ROLE_NAMES = {"dk1": "text", "lt1": "background", "dk2": "primary", "lt2": "surface", "accent1": "primary", "accent2": "accent", "hlink": "primary", "folHlink": "text-muted"}


# ---------------------------------------------------------------- what the brand allows

def lab(h):
    rgb = [c / 255 for c in hex_to_rgb(h)]
    rgb = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in rgb]
    xyz = [sum(m * c for m, c in zip(row, rgb)) / w for row, w in (((.4124, .3576, .1805), .95047), ((.2126, .7152, .0722), 1), ((.0193, .1192, .9505), 1.08883))]
    f = [c ** (1 / 3) if c > .008856 else 7.787 * c + 16 / 116 for c in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def distance(a, b):
    return sum((x - y) ** 2 for x, y in zip(lab(a), lab(b))) ** .5


def family_key(name):
    """'Archivo SemiBold', 'Archivo-Bold' and 'Archivo Variable' are all Archivo."""
    k = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", name).replace("-", " ").replace("_", " ").replace(",", " ").lower()
    k = re.sub(rf"(?:\s+{WEIGHTS})+$", "", k.strip())
    return re.sub(r"\s+", "", k)


class Brand:
    def __init__(self, pack):
        self.pack, self.name = pack, pack.name
        self.colours, self.roles = {}, {}
        for theme in pack.themes.values():
            for path, t in theme.items():
                if t.get("$type") == "color":
                    self.colours.setdefault(to_hex(resolve(theme, path)), path.replace("color.", "").replace("brand.", "").replace("role.", ""))
        for r in ("text", "background", "surface", "primary", "accent", "text-muted"):
            try:
                self.roles[r] = pack.color(f"color.role.{r}", self.page_theme(pack))
            except BrandError:
                pass
        for b in pack.m("backgrounds.items", []) or []:
            self.colours.setdefault(b["colors"]["base"].upper(), "background")
        self.extra = set()   # colours inside the brand's own logo and element files
        files = [v["file"] for v in logo_variants(pack)] + [f for e in pack.m("elements.items", []) or [] for f in e["files"].values()]
        for f in files:
            if f.endswith(".svg") and os.path.exists(pack.path(f)):
                with open(pack.path(f), encoding="utf-8", errors="replace") as fh:
                    self.extra |= {c.upper() for c in re.findall(r"#[0-9a-fA-F]{6}\b", fh.read())}
        self.fonts, self.main, self.chosen = {}, {}, set()   # chosen: named by the owner, not only a fallback
        for path in pack.base:
            if path.startswith("font.family."):
                stack = resolve(pack.base, path)
                stack = stack if isinstance(stack, list) else [stack]
                self.main[path.split(".")[-1]] = stack[0]
                self.chosen.add(family_key(stack[0]))
                for f in stack:
                    if f not in GENERIC_FAMILIES and not f.startswith("-"):
                        self.fonts.setdefault(family_key(f), f)
        self.subs = pack.m("typography.substitutions", {}) or {}
        for swap in self.subs.values():
            for f in swap.values():
                self.fonts.setdefault(family_key(f), f)
                self.chosen.add(family_key(f))
        for f in pack.m("typography.fonts", []) or []:
            self.fonts.setdefault(family_key(f["family"]), f["family"])
            self.chosen.add(family_key(f["family"]))
        self.avoid = pack.m("voice.wordList.avoid", []) or []
        self.allowed = pack.m("decisions.allowedInFiles", []) or []
        self.marks = logo_marks.load(pack)

    def has_colour(self, h):
        """The brand's own value, or one so close that it's only rounding."""
        return any(max(abs(a - b) for a, b in zip(hex_to_rgb(h), hex_to_rgb(k))) <= 2 for k in list(self.colours) + list(self.extra))

    @staticmethod
    def page_theme(pack):
        """The theme with the lightest background. Office files name their colours "dark text on light", also when the brand's default is dark."""
        light = {}
        for t in pack.themes:
            try:
                light[t] = contrast(pack.color("color.role.background", t), "#000000")
            except BrandError:
                pass
        return max(light, key=light.get) if light else None

    def is_mix(self, h):
        """Halfway between two of the brand's main colours, as see-through colours and hover states are."""
        main, c = list(dict.fromkeys(self.roles.values())), hex_to_rgb(h)
        for i, a in enumerate(map(hex_to_rgb, main)):
            for b in map(hex_to_rgb, main[i + 1:]):
                d = [y - x for x, y in zip(a, b)]
                size = sum(x * x for x in d)
                t = max(0, min(1, sum((p - x) * k for p, x, k in zip(c, a, d)) / size)) if size else 0
                if max(abs(p - x - t * k) for p, x, k in zip(c, a, d)) <= 4:
                    return True
        return False

    def excused(self, kind, value):
        return next((d for d in self.allowed if d["kind"] == kind and d["value"].lower() == value.lower()), None)

    def nearest(self, h, backgrounds=()):
        """Closest brand colour. For text, only colours that stay readable on every background it stands on."""
        chroma = lambda c: (lab(c)[1] ** 2 + lab(c)[2] ** 2) ** .5
        options = sorted(self.colours, key=lambda k: distance(h, k))
        if chroma(h) > 25:   # a strong colour becomes one of the brand's strong colours, not a grey that happens to be as light
            options = [k for k in options if chroma(k) > 20] + [k for k in options if chroma(k) <= 20]
        readable = [k for k in options if all(contrast(k, b) >= 4.5 for b in backgrounds)]
        return (readable or options)[0] if options else None

    def font_for(self, kind, slot=""):
        """The font to write into this kind of file: the approved substitute for Office files, the brand font elsewhere."""
        font = self.main.get("heading" if slot == "mj" else "body") or next(iter(self.main.values()), None)
        return (self.subs.get({"pptx": "slides", "docx": "documents"}.get(kind, ""), {}) or {}).get(font, font)


# ---------------------------------------------------------------- findings

def finding(level, kind, value, title, uses=(), fix=None, note=None):
    places = []
    for u in uses:
        spot = u["where"] + (f": \"{u['text']}\"" if u.get("text") else "")
        if spot not in places:
            places.append(spot)
    f = {"id": hashlib.sha1(f"{kind}|{value}".encode("utf-8")).hexdigest()[:6], "level": level, "kind": kind, "value": value, "title": title, "count": len(places), "places": places[:6]}
    if fix:
        f["fix"] = fix
    if note:
        f["note"] = note
    return f


def check_colours(facts, brand, out):
    if not brand.colours:
        out["byEye"].append("The brand has no colours defined yet, so colours weren't checked.")
        return
    groups, tints, loose = {}, {}, {}
    for c in facts.colours:
        if brand.has_colour(c["hex"]):
            continue
        if c["what"] in ("drawing", "code") and c["soft"] or facts.kind == "image":
            if not brand.is_mix(c["hex"]) and not (facts.kind == "image" and distance(c["hex"], brand.nearest(c["hex"])) < 12):
                loose.setdefault(c["hex"], []).append(c)
            continue
        (tints if c["base"] != c["hex"] and brand.has_colour(c["base"]) else groups).setdefault((c["hex"], c["via"] if c["via"] in facts.theme else "", c["base"]), []).append(c)
    fine = not groups and not loose
    loose = {h: u for h, u in loose.items() if not brand.excused("colour", h)}
    if loose:
        named = ", ".join(list(loose)[:8]) + (f" and {len(loose) - 8} more" if len(loose) > 8 else "")
        where, note = ("the picture", "Read from the picture, so approximate. Photos and other companies' logos are fine.") if facts.kind == "image" else \
            ("drawings or code", "Shades in a drawing are often on purpose. Look whether they still feel like the brand.")
        out["findings"].append(finding("look", "colour", "loose", f"{len(loose)} colour{'s' if len(loose) != 1 else ''} in {where} {'are' if len(loose) != 1 else 'is'} not from the brand: {named}",
                                       [{"where": u["what"] if facts.kind == "image" else u["where"]} for us in loose.values() for u in us], note=note))
    for (h, slot, base), uses in groups.items():
        value = h + (f" theme:{slot}" if slot else "")
        if brand.excused("colour", h):
            out["ok"].append(f"{h}: allowed by the brand owner ({brand.excused('colour', h)['reason']})")
            continue
        firm = [u for u in uses if not u["soft"]]
        backs = {u["bg"] for u in uses if u["what"] == "text" and u.get("bg") and brand.has_colour(u["bg"])}
        target = brand.nearest(h, backs)
        near = brand.nearest(h)
        what = ", ".join(dict.fromkeys(u["what"] for u in uses))
        plain = h in ("#000000", "#FFFFFF")
        if plain:
            word, role = ("Black", "text") if h == "#000000" else ("White", "background")
            title = f"{word} is used ({what}). The brand's {role} colour is {brand.roles.get(role, near)}"
            target = brand.roles.get(role, target) if set(u["what"] for u in uses) == {"text"} and h == "#000000" else target
        elif distance(h, brand.nearest(h)) < 3 and h == base:
            title = f"{h} ({what}) is almost the brand's {brand.colours[near]} {near}, but not the same"
        elif brand.is_mix(h) and h == base:
            title = f"{h} ({what}) is a mix of two brand colours, not one of them"
            firm = []
        elif distance(h, brand.nearest(h)) < 6 and h == base:
            title = f"{h} ({what}) is almost the brand's {brand.colours[near]} {near}, but not the same"
        else:
            title = f"{h} ({what}) isn't a brand colour"
        if slot:
            title += f". It comes from the file's theme ({slot})"
        if slot:   # a theme colour has a job, so its replacement is the brand colour with the same job
            menu = series(brand)
            target = brand.roles.get(ROLE_NAMES.get(slot, "")) or (menu[(int(slot[-1]) - 1) % len(menu)] if slot.startswith("accent") else target)
        level = "look" if not firm or plain or base in ("#000000", "#FFFFFF") else "must"
        note = None
        if not firm and all(u["soft"] for u in uses):
            note = "It's inside a chart, diagram or highlight. Leave it if it belongs to another source."
        fix = {"type": "theme", "slot": slot, "from": base, "to": target} if slot else {"type": "colour", "from": h, "to": target}
        fix = fix if facts.kind in ("pptx", "docx", "html") else None
        if slot and h != base:
            note = f"It's a lighter or darker version of the theme colour {base}. The suggestion replaces that one."
        out["findings"].append(finding(level, "colour", value, title, uses, fix, note))
    if fine and facts.kind != "pdf" and facts.colours:
        out["ok"].append("Every colour that could be read is a brand colour" + (" or a tint of one" if tints else ""))
    if facts.theme:
        used = {c["via"] for c in facts.colours}
        idle = [s for s in ("accent1", "accent2", "accent3", "accent4", "accent5", "accent6") if s in facts.theme and s not in used and not brand.has_colour("#" + facts.theme[s])]
        if idle:
            out["findings"].append(finding("look", "theme", ",".join(idle), "The colour menu of this file still offers colours that aren't the brand's, so the next shape or chart will be off brand",
                                           fix={"type": "slots", "slots": idle}))


def check_fonts(facts, brand, out):
    if not brand.fonts:
        out["byEye"].append("The brand has no fonts defined yet, so fonts weren't checked.")
        return
    groups = {}
    for f in facts.fonts:
        if family_key(f["family"]) not in brand.chosen:
            slot = f["via"] if f["via"] in ("mj", "mn") else ""
            groups.setdefault((f["family"], slot), []).append(f)
    for (name, slot), uses in groups.items():
        if brand.excused("font", name):
            out["ok"].append(f"{name}: allowed by the brand owner ({brand.excused('font', name)['reason']})")
            continue
        backup = family_key(name) in brand.fonts
        firm = [u for u in uses if not u["soft"]] and not backup
        title = (f"{name} is only the brand's fallback font" if backup else f"{name} isn't a brand font") + (f". It's the file's {'heading' if slot == 'mj' else 'body'} font" if slot else "")
        to = brand.font_for(facts.kind, slot)
        fix = {"type": "font", "from": name, "to": to, **({"slot": slot} if slot else {})} if facts.kind in ("pptx", "docx", "html") and to else None
        out["findings"].append(finding("must" if firm else "look", "font", name + (f" theme:{slot}" if slot else ""), title, uses, fix, f"The brand uses {to}" + (" in this kind of file" if to not in brand.main.values() else "") if to else None))
    if not groups and facts.fonts:
        used = sorted({f["family"] for f in facts.fonts})
        out["ok"].append("Fonts: " + ", ".join(used))


def check_words(facts, brand, out):
    if not brand.avoid or not facts.texts:
        return
    hits = 0
    for word in brand.avoid:
        rx = re.compile(r"(?<!\w)" + r"[\s\-‐-―]+".join(re.escape(p) for p in re.split(r"[\s\-]+", word)) + r"(?!\w)", re.I)
        uses = []
        for text, where in facts.texts:
            m = rx.search(text)
            if m:
                a, b = max(0, m.start() - 25), m.end() + 25
                uses.append({"where": where, "text": ("…" if a else "") + " ".join(text[a:b].split()) + ("…" if b < len(text) else "")})
        if not uses:
            continue
        if brand.excused("word", word):
            out["ok"].append(f"\"{word}\": allowed by the brand owner ({brand.excused('word', word)['reason']})")
            continue
        hits += 1
        out["findings"].append(finding("must", "word", word, f"\"{word}\" is on the brand's list of words to avoid", uses, note="Rewrite the sentence; swapping one word rarely reads well."))
    if not hits:
        out["ok"].append("No words from the avoid list")


def check_contrast(facts, brand, out):
    bad, seen = {}, 0
    for p in facts.pairs:
        seen += 1
        need = 3 if p["size"] >= 24 or (p["bold"] and p["size"] >= 18.6) else 4.5
        r = contrast(p["fg"], p["bg"])
        if r < need - .05:
            bad.setdefault((p["fg"], p["bg"], need), []).append(p)
    for (fg, bg, need), uses in bad.items():
        out["findings"].append(finding("must", "contrast", f"{fg} on {bg}", f"Hard to read: {fg} text on {bg} has a contrast of {contrast(fg, bg):.1f}, and it needs {need}", uses,
                                       note="Change the text or the background to a pair from the brand's colour table."))
    if seen and not bad:
        out["ok"].append(f"Text is readable in all {seen} places where the background is a plain colour")
    if facts.unseen:
        out["byEye"].append("Some text stands on a picture or its background couldn't be read. Look whether it's easy to read.")


def minimum(brand, vid):
    v = next((v for v in logo_variants(brand.pack) if v["id"] == vid), {})
    m = v.get("minSize") or (brand.pack.m("logo.minSize") if (brand.pack.m("logo.minSize") or {}).get("appliesTo", vid) == vid else None)
    return m["value"] if m and m.get("unit") == "px" else None


def check_logos(facts, brand, out):
    if facts.kind not in ("pptx", "docx", "html"):
        return
    if not logo_variants(brand.pack):
        return
    found, others = 0, []
    for i, im in enumerate(facts.images):
        hit = logo_marks.recognise(im["data"], brand.marks)
        if not hit:
            if re.search(r"logo|brand|wordmark", im["name"], re.I):
                others.append(im["where"])
            continue
        found += 1
        wrong, fix, swap = [], {}, None
        if hit["stretched"]:
            wrong.append("the picture file itself is stretched")
        elif im["w"] and im["h"] and hit["aspect"] and not im["cropped"]:
            size = natural(im["data"])
            if size and not .96 < (im["w"] / im["h"]) / (size[0] / size[1]) < 1.04:
                wrong.append("stretched")
                fix["ratio"] = size[0] / size[1]
        if min(im["rotation"], 360 - im["rotation"]) > 1:
            wrong.append("turned")
            fix["straight"] = True
        if im["flipped"] or hit["flipped"]:
            wrong.append("mirrored")
            if im["flipped"] and not hit["flipped"]:
                fix["unflip"] = True
        if hit["recoloured"]:
            wrong.append("in colours the brand's logo doesn't have")
        if im["cropped"]:
            wrong.append("cropped")
        small = minimum(brand, hit["id"])
        if small and im["w"] and im["w"] < small - 1:
            wrong.append(f"too small ({round(im['w'])}px wide, the minimum is {small:g}px)")
        if im["bg"] and hit["colours"] and not hit["recoloured"] and contrast(hit["colours"][0], im["bg"]) < 1.6:
            wrong.append("hard to see on its background")
            dark = contrast(im["bg"], "#FFFFFF") > contrast(im["bg"], "#000000")
            here = next((v for v in logo_variants(brand.pack) if v["id"] == hit["id"]), {})
            better = (find_variant(brand.pack, layout=here.get("layout"), colour="negative" if dark else "full")
                      or find_variant(brand.pack, layout=here.get("layout"), background="dark" if dark else "light"))
            swap = f"Put {better['file']} there instead." if better and better["id"] != hit["id"] else "Put it on a panel in a colour it was made for."
        if wrong:
            out["findings"].append(finding("must", "logo", f"{im['where']}|{i}", f"The logo ({hit['id']}) is " + ", ".join(wrong), [{"where": im["where"]}],
                                           {"type": "logo", **fix, "ref": im["ref"], "w": im["w"], "h": im["h"]} if fix and im["ref"] else None,
                                           "Use the official file from the brand pack's logo table." if hit["recoloured"] or hit["stretched"] or im["cropped"] else swap))
        else:
            out["ok"].append(f"Logo ({hit['id']}): right shape, colours and size ({im['where']})")
    if others:
        out["findings"].append(finding("look", "logo", "unknown", "A picture is called a logo but isn't one of the brand's current logo files. An old logo, or another company's?", [{"where": w} for w in others]))
    if not found:
        out["byEye"].append("The brand's logo wasn't recognised in this file. If it should have one, check that it's there and is the official file.")
    if not logo_marks.pillow():
        out["byEye"].append("Logos were only compared as exact copies, because Pillow isn't installed. Look at them yourself.")


def natural(data):
    head = data[:3000].decode("utf-8", "ignore")
    if "<svg" in head:
        m = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', head)
        return (float(m.group(1)), float(m.group(2))) if m else None
    Image = logo_marks.pillow()
    if not Image:
        return None
    import io
    try:
        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return None


def check(path, brand, skip=()):
    ext = os.path.splitext(path)[1].lower()
    if ext in OLD:
        raise ValueError(f"{ext} files can't be read. Save it as {OLD[ext]} first")
    if ext not in READERS:
        raise ValueError(f"can't check {ext or 'this'} files. Use PowerPoint, Word, a web page (HTML), a PDF or an image")
    facts = READERS[ext](path)
    out = {"file": os.path.basename(path), "format": facts.kind, "read": facts.count, "brand": brand.name, "version": brand.pack.m("brand.version"),
           "exact": facts.kind in ("pptx", "docx") or facts.count == "opened in a browser", "findings": [], "ok": [], "byEye": [], "notes": facts.notes}
    for step in (check_colours, check_fonts, check_logos, check_contrast, check_words):
        step(facts, brand, out)
    if facts.kind == "pdf":
        out["byEye"].append("Fonts and wording were read from the PDF. Open the pages and judge colours, logo and layout by eye, and say that this part is approximate.")
    elif facts.kind == "image":
        out["byEye"].append("An image has no fonts, words or logo that can be read exactly. Look at it, and say that the result is approximate.")
    elif any(im for im in facts.images):
        out["byEye"].append(f"Pictures inside the file ({len(facts.images)}) aren't checked for style. Look at them.")
    out["findings"] = sorted((f for f in out["findings"] if f["id"] not in skip), key=lambda f: (f["level"] != "must", ["logo", "colour", "font", "contrast", "word", "theme"].index(f["kind"]), -f["count"]))
    out["must"] = sum(f["level"] == "must" for f in out["findings"])
    return out, facts


# ---------------------------------------------------------------- corrected copy

def next_name(path):
    """deck.pptx -> deck-v2.pptx, deck-v2.pptx -> deck-v3.pptx. Never an existing file."""
    stem, ext = os.path.splitext(path)
    m = re.search(r"-v(\d+)$", stem)
    base, n = (stem[:m.start()], int(m.group(1))) if m else (stem, 1)
    while True:
        n += 1
        if not os.path.exists(f"{base}-v{n}{ext}"):
            return f"{base}-v{n}{ext}"


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")


def fix_office(path, target, fixes, brand):
    """Rewrite only the values that are off, and copy everything else byte for byte."""
    def slot_colour(xml, slot, to):
        return re.sub(rf"(<a:{slot}>).*?(</a:{slot}>)", lambda m: f'{m.group(1)}<a:srgbClr val="{to[1:]}"/>{m.group(2)}', xml, flags=re.S)

    def edit(name, xml):
        theme = bool(re.search(r"theme/theme\d+\.xml$", name))
        for f in fixes:
            t = f["type"]
            if t == "colour" and not theme:
                a, b = f["from"][1:], f["to"][1:]
                xml = re.sub(rf'(<a:srgbClr val="){a}(")', rf"\g<1>{b}\2", xml, flags=re.I)
                xml = re.sub(rf'(<w:color\b[^>]*?w:val="|w:fill="|w:color="){a}(")', rf"\g<1>{b}\2", xml, flags=re.I)
            elif t == "theme" and theme:
                xml = slot_colour(xml, f["slot"], f["to"])
            elif t == "slots" and theme:
                for slot, to in f["colours"].items():
                    xml = slot_colour(xml, slot, to)
            elif t == "font" and f.get("slot") and theme:
                tag = "majorFont" if f["slot"] == "mj" else "minorFont"
                xml = re.sub(rf'(<a:{tag}>\s*<a:latin typeface=")[^"]*(")', lambda m: m.group(1) + esc(f["to"]) + m.group(2), xml)
            elif t == "font" and not f.get("slot") and not theme:
                xml = re.sub(r'(<a:latin\b[^>]*?typeface="|w:(?:ascii|hAnsi|cs|eastAsia)=")' + re.escape(esc(f["from"])) + '(")', lambda m: m.group(1) + esc(f["to"]) + m.group(2), xml)
            elif t == "logo" and name == f["ref"]["part"]:
                xml = fix_logo(xml, f)
        for f in fixes if name.startswith("word/") and not theme else []:
            if f["type"] == "theme":   # Word also stores the worked-out colour next to the theme name; keep them in step
                xml = re.sub(r"<w:color\b[^>]*>", lambda m: stored(m.group(0), f["slot"], f["to"]), xml)
            elif f["type"] == "colour" and f["from"] == "#000000" and name == "word/styles.xml":   # black because nothing is set
                xml = re.sub(r"(<w:rPrDefault>\s*<w:rPr>)(.*?)(</w:rPr>)", lambda m: m.group(1) + with_colour(m.group(2), f["to"][1:]) + m.group(3), xml, flags=re.S)
        return xml

    with zipfile.ZipFile(path) as src, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if re.match(r"(ppt|word)/.*\.xml$", item.filename):
                try:
                    text = data.decode("utf-8")
                    new = edit(item.filename, text)
                    data = new.encode("utf-8") if new != text else data
                except UnicodeDecodeError:
                    pass
            dst.writestr(item, data)


def stored(tag, slot, to):
    """A <w:color> tag that points to a changed theme colour, with its stored value worked out again."""
    named = re.search(r'w:themeColor="(\w+)"', tag)
    if not named or WORD_SLOTS.get(named.group(1), named.group(1)) != slot:
        return tag
    tint, shade = re.search(r'w:themeTint="(\w+)"', tag), re.search(r'w:themeShade="(\w+)"', tag)
    mods = [("lumMod", int(tint.group(1), 16) / 255), ("lumOff", 1 - int(tint.group(1), 16) / 255)] if tint else [("lumMod", int(shade.group(1), 16) / 255)] if shade else []
    return re.sub(r'w:val="[^"]*"', f'w:val="{modify(to[1:], mods)}"', tag)


def with_colour(props, value):
    if "<w:color" in props:
        return props
    after = re.search(r"<w:(?:spacing|w|kern|position|sz|szCs|highlight|u|effect|bdr|shd|fitText|vertAlign|rtl|cs|em|lang|eastAsianLayout|specVanish|oMath)\b", props)
    at = after.start() if after else len(props)   # Word is strict about the order of these
    return props[:at] + f'<w:color w:val="{value}"/>' + props[at:]


def fix_logo(xml, f):
    ref, tag = f["ref"], "p:pic" if "<p:pic>" in xml else "w:drawing"
    cid = "p:cNvPr" if tag == "p:pic" else "wp:docPr"

    def one(m):
        block = m.group(0)
        if not re.search(rf'<{cid}\b[^>]*\bid="{ref["id"]}"', block):
            return block
        if f.get("straight"):
            block = re.sub(r'(<a:xfrm\b[^>]*?) rot="-?\d+"', r"\1", block)
        if f.get("unflip"):
            block = re.sub(r'(<a:xfrm\b[^>]*?) flip[HV]="1"', r"\1", re.sub(r'(<a:xfrm\b[^>]*?) flip[HV]="1"', r"\1", block))
        ratio = f.get("ratio")
        if ratio:   # keep it inside the box it had, in the middle
            ratio = ratio * ref["sy"] / ref["sx"]
            ext = re.search(r'<a:ext cx="(\d+)" cy="(\d+)"', block)
            w, h = int(ext.group(1)), int(ext.group(2))
            nw, nh = (w, round(w / ratio)) if w / h < ratio else (round(h * ratio), h)
            block = re.sub(r'<(a:ext|wp:extent) cx="\d+" cy="\d+"', lambda e: f'<{e.group(1)} cx="{nw}" cy="{nh}"', block)
            if tag == "p:pic":
                block = re.sub(r'<a:off x="(-?\d+)" y="(-?\d+)"', lambda o: f'<a:off x="{int(o.group(1)) + (w - nw) // 2}" y="{int(o.group(2)) + (h - nh) // 2}"', block)
        return block
    return re.sub(rf"<{tag}\b.*?</{tag}>", one, xml, flags=re.S)


def fix_html(path, target, fixes):
    with open(path, encoding="utf-8", newline="") as fh:
        source = fh.read()
    edits = []
    for f in fixes:
        if f["type"] == "colour":
            edits += [(a, b, f["to"] + (source[a + 7:b] if re.fullmatch("#[0-9a-fA-F]{8}", source[a:b]) else "")) for a, b, h, *_ in colour_spots(source) if h == f["from"] and not re.search(r"a\(", source[a:b])]
        elif f["type"] == "font":
            edits += [(a, b, f["to"]) for a, b, name, _ in font_spots(source) if name == f["from"]]
    for a, b, new in sorted(set(edits), reverse=True):
        source = source[:a] + new + source[b:]
    with open(target, "w", encoding="utf-8", newline="") as fh:
        fh.write(source)


def series(brand):
    """Colours for a file's theme menu: the brand's, in the order of the brand pack's chart colours."""
    from_roles = [brand.roles.get("primary"), brand.roles.get("accent")]
    rest = [to_hex(resolve(brand.pack.base, p)) for p in brand.pack.base if p.startswith("color.brand.")]
    back = brand.roles.get("background", "#FFFFFF")
    out = [c for c in dict.fromkeys(from_roles + rest) if c and contrast(c, back) >= 1.8]
    greys = [to_hex(resolve(brand.pack.base, p)) for p in ("color.neutral.500", "color.neutral.700", "color.neutral.300") if p in brand.pack.base]
    return list(dict.fromkeys(out + greys)) or list(brand.colours)


def make_copy(path, brand, report, chosen, uses, target):
    fixes, left = [], []
    for f in report["findings"]:
        if chosen != "all" and f["id"] not in chosen:
            continue
        if chosen == "all" and f["level"] == "look" and f["kind"] != "theme" and f["value"].split()[0] != "#000000":
            continue
        if not f.get("fix"):
            left.append(f)
            continue
        x = dict(f["fix"])
        if f["id"] in uses:
            if x["type"] not in ("colour", "theme", "font"):
                raise ValueError(f"{f['id']} doesn't take another value")
            x["to"] = uses[f["id"]].upper() if x["type"] != "font" else uses[f["id"]]
            if x["type"] != "font" and not re.fullmatch("#[0-9A-F]{6}", x["to"]):
                raise ValueError(f"{uses[f['id']]} isn't a colour like #14213D")
        if x["type"] == "slots":
            menu = series(brand)
            x["colours"] = {s: menu[(int(s[-1]) - 1) % len(menu)] for s in x["slots"]}
        fixes.append(x)
    if not fixes:
        return None, left
    (fix_html(path, target, fixes) if report["format"] == "html" else fix_office(path, target, fixes, brand))
    return fixes, left


# ---------------------------------------------------------------- report

def show(r):
    how = "exact" if r["exact"] else "approximate"
    lines = [f"{r['file']} against {r['brand']} v{r['version']} ({r['read']}, {how})", ""]
    for level, title in (("must", "MUST FIX"), ("look", "WORTH A LOOK")):
        group = [f for f in r["findings"] if f["level"] == level]
        if group:
            lines.append(title)
        for f in group:
            lines.append(f"  [{f['id']}] {f['title']}")
            lines += [f"      {p}" for p in f["places"]] + ([f"      and {f['count'] - 6} more"] if f["count"] > 6 else [])
            x = f.get("fix")
            if x and x.get("to"):
                lines.append(f"      suggestion: {x['to']}")
            elif x:
                lines.append("      can be corrected in a copy")
            if f.get("note"):
                lines.append(f"      {f['note']}")
        lines += [""] if group else []
    if not r["findings"]:
        lines += ["Nothing off brand was found.", ""]
    for title, key in (("FINE", "ok"), ("LOOK YOURSELF", "byEye"), ("NOTES", "notes")):
        if r[key]:
            lines += [title] + [f"  {x}" for x in dict.fromkeys(r[key])] + [""]
    return "\n".join(lines).rstrip()


def main():
    ap = argparse.ArgumentParser(description="Check a finished file against the brand", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("file")
    ap.add_argument("--brand", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fix", metavar="all|IDS")
    ap.add_argument("--use", action="append", default=[], metavar="ID=VALUE")
    ap.add_argument("--skip", default="")
    ap.add_argument("-o", "--out")
    a = ap.parse_args()
    try:
        if not os.path.isfile(a.file):
            raise ValueError(f"file not found: {a.file}")
        brand = Brand(load_pack(a.brand))
        skip = {x.strip() for x in a.skip.split(",") if x.strip()}
        report, _ = check(a.file, brand, skip)
        if a.fix:
            if report["format"] not in ("pptx", "docx", "html"):
                raise ValueError("a corrected copy can only be made from PowerPoint, Word or HTML. Ask for the editable file")
            chosen = "all" if a.fix == "all" else {x.strip() for x in a.fix.split(",")}
            unknown = set() if chosen == "all" else chosen - {f["id"] for f in report["findings"]}
            uses = dict(u.split("=", 1) for u in a.use if "=" in u)
            unknown |= set(uses) - {f["id"] for f in report["findings"]}
            if unknown:
                raise ValueError("no finding has id " + ", ".join(sorted(unknown)))
            target = a.out or next_name(a.file)
            if os.path.exists(target):
                raise ValueError(f"{target} exists already. Give another name with -o")
            fixes, left = make_copy(a.file, brand, report, chosen, uses, target)
            if fixes is None:
                raise ValueError("none of these can be corrected automatically. Change them in the file by hand")
            after, _ = check(target, brand, skip)
            if a.json:
                print(json.dumps({"copy": target, "fixed": len(fixes), "before": report, "after": after}, indent=2, ensure_ascii=False, default=str))
            else:
                print(f"Saved a corrected copy: {target}\nThe original wasn't changed. {len(fixes)} correction{'s' if len(fixes) != 1 else ''} made. The copy, checked again:\n\n{show(after)}")
            sys.exit(1 if after["must"] else 0)
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str) if a.json else show(report))
        sys.exit(1 if report["must"] else 0)
    except (ValueError, BrandError, KeyError, zipfile.BadZipFile) as e:
        print(f"can't check this file: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
