#!/usr/bin/env python3
"""Save finished examples, interesting backgrounds and small brand elements in a brand pack, so Claude can look at them
on any account, with no earlier work to go by.

  example    <pack> <image> --type "social post" --idea "how the picture says it" [--take "what to learn from it"]
             [--id ID] [--source FILE] [--elements a,b]
  background <pack> <image> --theme dark --text top|left|none --clear 0.5 [--use TEXT] [--idea TEXT] [--id ID] [--source FILE]
             a finished background without text: a scene you drew, or the owner's own image. --clear is the share of the frame,
             from the top or the left, that is kept free for text. The contrast there is measured from the image itself.
  imagery    <pack> <image> [--take "what it teaches about the style"]     a photo or illustration that shows how pictures should look
  element    <pack> <id> --use "beside the eyebrow text" [--placement TEXT] [--avoid TEXT] [--light FILE] [--dark FILE] [--any FILE]
  remove     <pack> example|background|element|imagery <id, or the file for imagery>
  sheet      <pack> [-o overview.png]     one picture of everything, to look at first (packaging makes it too)

Add --generated to example, background and element for anything the owner hasn't seen yet: it counts as a proposal until they
say yes (brand_edit.py confirm --examples / --backgrounds / --elements, or draft.py accept).
A --source can be HTML, SVG, a script or an Office file. If it lies inside the pack it stays where it is, so files next to it
(styles, scripts) keep working. Images and the sheet need Pillow.
"""
import argparse
import datetime as dt
import os
import re
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import BrandError, contrast, load_pack, read_json, render_svg, write_json  # noqa: E402
from validate_brand import validate  # noqa: E402

IMAGES = {".png", ".jpg", ".jpeg", ".webp"}


def pillow():
    try:
        from PIL import Image
        return Image
    except ImportError:
        raise SystemExit("this command needs Pillow (pip install pillow)")


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "item"


def keep(pack_dir, src, folder, name):
    """Copy a file into the pack (unless it's already in it) and return its path relative to the pack."""
    if not os.path.isfile(src):
        raise SystemExit(f"file not found: {src}")
    root = os.path.realpath(pack_dir)
    real = os.path.realpath(src)
    if real.startswith(root + os.sep):
        return os.path.relpath(real, root).replace(os.sep, "/")
    rel = f"assets/{folder}/{name}{os.path.splitext(src)[1].lower()}"
    os.makedirs(os.path.join(root, "assets", folder), exist_ok=True)
    shutil.copyfile(src, os.path.join(root, rel))
    return rel


def save(pack_dir, section, entry):
    """Add or replace the entry, and put everything back if the pack no longer validates."""
    path = os.path.join(pack_dir, "brand.json")
    before, m = read_json(path), read_json(path)
    part = m.setdefault(section, {})
    items = part.setdefault("items", [])
    at = next((i for i, x in enumerate(items) if x["id"] == entry["id"]), None)
    if at is None:
        items.append(entry)
    else:
        items[at] = entry
    m["brand"]["updated"] = dt.date.today().isoformat()
    write_json(path, m)
    errors, _ = validate(pack_dir)
    if errors:
        write_json(path, before)
        raise SystemExit("not saved:\n  " + "\n  ".join(errors))
    print(f"saved {section[:-1]} '{entry['id']}'" + (" as a proposal" if entry.get("generated") else "")
          + (" under finished examples. Tell the owner where it went" if section == "examples" else ""))


def stamp(a):
    return {"generated": f"made with Claude on {dt.date.today().isoformat()}"} if a.generated else {}


def image_size(path):
    if os.path.splitext(path)[1].lower() not in IMAGES:
        raise SystemExit("give a PNG, JPG or WebP image (export the page, slide or design first)")
    with pillow().open(path) as im:
        return im.size


def cmd_example(a):
    w, h = image_size(a.image)
    eid = a.id or slug(os.path.splitext(os.path.basename(a.image))[0])
    entry = {"id": eid, "file": keep(a.pack, a.image, "examples", eid)}
    if a.source:
        entry["source"] = keep(a.pack, a.source, "examples", eid)
    entry.update({"type": a.type, "size": f"{w}x{h}", "idea": a.idea})
    if a.take:
        entry["take"] = a.take
    if a.elements:
        entry["elements"] = [x.strip() for x in a.elements.split(",") if x.strip()]
    save(a.pack, "examples", {**entry, **stamp(a)})


def text_area(im, side, clear):
    """(typical colour, hardest colour to read on for light text, same for dark text) of the area kept free for text.

    The image is reduced first, so a single star or a hairline doesn't count, but a shape behind a letter does.
    """
    w, h = im.size
    box = (0, 0, w, max(1, int(h * clear))) if side == "top" else (0, 0, max(1, int(w * clear)), h)
    part = im.convert("RGB").crop(box)
    part.thumbnail((160, 160), pillow().BOX)
    data = part.tobytes()
    px = sorted((data[i:i + 3] for i in range(0, len(data), 3)), key=lambda p: .2126 * p[0] + .7152 * p[1] + .0722 * p[2])
    hx = ["#%02X%02X%02X" % tuple(px[int((len(px) - 1) * q)]) for q in (.5, .99, .01)]
    return hx


def cmd_background(a):
    w, h = image_size(a.image)
    pack = load_pack(a.pack)
    if a.theme not in pack.themes:
        raise SystemExit(f"the brand has no '{a.theme}' theme (it has: {', '.join(pack.themes)})")
    bid = a.id or slug(os.path.splitext(os.path.basename(a.image))[0])
    try:
        text, muted = pack.color("color.role.text", a.theme), pack.color("color.role.text-muted", a.theme)
    except BrandError:
        raise SystemExit("set the colour roles first (brand_edit.py derive): the text area is checked against them")
    side, clear = ("top", 1) if a.text == "none" else (a.text, a.clear)
    with pillow().open(a.image) as im:
        base, light, dark = text_area(im, side, clear)
    worst = min((light, dark), key=lambda c: contrast(text, c))
    ratio = min(contrast(text, worst), contrast(muted, worst))
    if a.text != "none" and ratio < 4.5:
        raise SystemExit(f"not saved: text in the {side} {round(clear * 100)}% drops to {ratio:.1f}:1 (4.5:1 needed). "
                         "Calm that area, or lower --clear so it ends before the picture starts.")
    colors = {"base": base, "ink": worst, "opacity": 1} if a.text != "none" else \
        {"base": pack.color("color.role.background", a.theme), "ink": pack.color("color.role.background", a.theme), "opacity": 0}
    entry = {"id": bid, "file": keep(a.pack, a.image, "backgrounds", bid)}
    if a.source:
        entry["source"] = keep(a.pack, a.source, "backgrounds", bid)
    entry.update({"theme": a.theme, "style": "scene", "size": f"{w}x{h}", "layout": "beside", "colors": colors,
                  "textArea": {"side": side, "box": [0, 0, 1, clear] if side == "top" else [0, 0, clear, 1]} if a.text != "none"
                  else {"side": "top", "box": [0, 0, 0, 0]}})
    for k in ("use", "idea"):
        if getattr(a, k):
            entry[k] = getattr(a, k)
    save(a.pack, "backgrounds", {**entry, **stamp(a)})


def cmd_element(a):
    files = {t: keep(a.pack, f, "elements", slug(a.id) + ("" if t == "any" else f"-{t}")) for t, f in
             (("light", a.light), ("dark", a.dark), ("any", a.any)) if f}
    if not files:
        raise SystemExit("give at least one file: --light, --dark or --any")
    entry = {"id": slug(a.id), "files": files, "use": a.use}
    for k in ("placement", "avoid"):
        if getattr(a, k):
            entry[k] = getattr(a, k)
    save(a.pack, "elements", {**entry, **stamp(a)})


def cmd_imagery(a):
    image_size(a.image)
    entry = {"file": keep(a.pack, a.image, "imagery", slug(os.path.splitext(os.path.basename(a.image))[0]))}
    if a.take:
        entry["take"] = a.take
    path = os.path.join(a.pack, "brand.json")
    before, m = read_json(path), read_json(path)
    part = m.setdefault("imagery", {})
    old = part.get("examples") or []
    at = next((i for i, e in enumerate(old) if (e if isinstance(e, str) else e["file"]) == entry["file"]), len(old))
    part["examples"] = old[:at] + [entry] + old[at + 1:]
    m["brand"]["updated"] = dt.date.today().isoformat()
    write_json(path, m)
    errors, _ = validate(a.pack)
    if errors:
        write_json(path, before)
        raise SystemExit("not saved:\n  " + "\n  ".join(errors))
    print(f"saved '{entry['file']}' under Imagery, as an example of the picture style\n"
          "Tell the owner where it went. A finished post, cover or slide belongs under finished examples instead (the example command)")


def cmd_remove(a):
    path = os.path.join(a.pack, "brand.json")
    m = read_json(path)
    if a.kind == "imagery":
        old = (m.get("imagery") or {}).get("examples") or []
        left = [e for e in old if (e if isinstance(e, str) else e["file"]) != a.id]
        if len(left) == len(old):
            raise SystemExit(f"no imagery example has the file {a.id}")
        m["imagery"]["examples"] = left
        write_json(path, m)
        print(f"removed '{a.id}' from Imagery (the file stays in assets/ until you delete it)")
        return
    items = (m.get(a.kind + "s") or {}).get("items", [])
    left = [x for x in items if x["id"] != a.id]
    if len(left) == len(items):
        raise SystemExit(f"no {a.kind} has id {a.id}")
    m[a.kind + "s"]["items"] = left
    write_json(path, m)
    print(f"removed {a.kind} '{a.id}' (its files stay in assets/ until you delete them)")


# ------------------------------------------------------------------ overview

def show_backgrounds(pack, limit=6):
    """The backgrounds worth looking at: drawn scenes and the brand's own image, one size of each where there are several."""
    picked, seen = [], set()
    for b in pack.m("backgrounds.items", []) or []:
        if b.get("style") in ("scene", "image", "custom"):
            key = re.sub(r"-\d+x\d+$", "", b["id"])
            if key not in seen:
                seen.add(key)
                picked.append(b)
    return picked[:limit]


def element_image(pack, e, theme, height):
    """The element as an image `height` pixels tall, or None when nothing here can draw an SVG."""
    Image = pillow()
    f = e["files"].get(theme) or e["files"].get("any")
    if not f:
        return None
    path = pack.path(f)
    if f.lower().endswith(".svg"):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "e.png")
            with open(path, encoding="utf-8") as fh:
                if not render_svg(fh.read(), out, 900):
                    return None
            im = Image.open(out).convert("RGBA")
            im.load()
    else:
        im = Image.open(path).convert("RGBA")
    im.thumbnail((height * 3, height))
    return im


def sheet(pack, out):
    """One picture: examples, then backgrounds, then elements on each theme's background. Returns None if there's nothing to show."""
    Image = pillow()
    examples, scenes, elements = (pack.m("examples.items", []) or [])[:12], show_backgrounds(pack), pack.m("elements.items", []) or []
    if not (examples or scenes or elements):
        return None
    width, gap, rows = 1800, 24, []

    def flow(images):
        row, used = [], gap
        for im in images:
            if row and used + im.width + gap > width:
                rows.append(row)
                row, used = [], gap
            row.append(im)
            used += im.width + gap
        if row:
            rows.append(row)

    def picture(rel, box):
        im = Image.open(pack.path(rel)).convert("RGB")
        im.thumbnail(box)
        return im
    flow([picture(e["file"], (860, 440)) for e in examples])
    flow([picture(b["file"], (560, 300)) for b in scenes])
    for theme in pack.themes:
        drawn = [im for im in (element_image(pack, e, theme, 110) for e in elements) if im]
        if drawn:
            try:
                bg = pack.color("color.role.background", theme)
            except BrandError:
                bg = "#FFFFFF"
            band = Image.new("RGB", (width - 2 * gap, 170), bg)
            x = 40
            for im in drawn:
                if x + im.width > band.width:
                    break
                band.paste(im, (x, (170 - im.height) // 2), im)
                x += im.width + 70
            rows.append([band])
    if not rows:
        return None
    canvas = Image.new("RGB", (width, gap + sum(max(i.height for i in r) + gap for r in rows)), "#8C8C8C")
    y = gap
    for r in rows:
        x = gap
        for im in r:
            canvas.paste(im, (x, y))
            x += im.width + gap
        y += max(i.height for i in r) + gap
    canvas.save(out)
    return out


def cmd_sheet(a):
    out = a.out or os.path.join(a.pack, "overview.png")
    print(sheet(load_pack(a.pack), out) or "nothing to show yet: add an example, a background or an element first")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("example")
    p.add_argument("pack"); p.add_argument("image"); p.add_argument("--type", required=True); p.add_argument("--idea", required=True)
    p.add_argument("--take"); p.add_argument("--id"); p.add_argument("--source"); p.add_argument("--elements")
    p.add_argument("--generated", action="store_true"); p.set_defaults(fn=cmd_example)
    p = sp.add_parser("background")
    p.add_argument("pack"); p.add_argument("image"); p.add_argument("--theme", required=True)
    p.add_argument("--text", choices=["top", "left", "none"], required=True); p.add_argument("--clear", type=float, default=.5)
    p.add_argument("--use"); p.add_argument("--idea"); p.add_argument("--id"); p.add_argument("--source")
    p.add_argument("--generated", action="store_true"); p.set_defaults(fn=cmd_background)
    p = sp.add_parser("element")
    p.add_argument("pack"); p.add_argument("id"); p.add_argument("--use", required=True); p.add_argument("--placement"); p.add_argument("--avoid")
    p.add_argument("--light"); p.add_argument("--dark"); p.add_argument("--any")
    p.add_argument("--generated", action="store_true"); p.set_defaults(fn=cmd_element)
    p = sp.add_parser("imagery")
    p.add_argument("pack"); p.add_argument("image"); p.add_argument("--take"); p.set_defaults(fn=cmd_imagery)
    p = sp.add_parser("remove")
    p.add_argument("pack"); p.add_argument("kind", choices=["example", "background", "element", "imagery"]); p.add_argument("id"); p.set_defaults(fn=cmd_remove)
    p = sp.add_parser("sheet"); p.add_argument("pack"); p.add_argument("-o", "--out"); p.set_defaults(fn=cmd_sheet)
    a = ap.parse_args()
    if getattr(a, "clear", .5) <= 0 or getattr(a, "clear", .5) > 1:
        ap.error("--clear is a share of the frame, between 0 and 1")
    a.fn(a)


if __name__ == "__main__":
    main()
