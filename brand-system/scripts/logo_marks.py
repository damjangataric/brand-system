"""Recognise the brand's logo inside a finished file, even as a PNG with another name.

A mark is a small description of a logo's shape: its outline on a 24x24 grid, its proportions and its main colours.
Packaging saves one per logo file (logo-marks.json), because drawing an SVG needs a renderer that a colleague may not have.
Needs Pillow. Without it, only exact copies of the logo files are recognised.
"""
import hashlib
import io
import os
import tempfile

from brandlib import hex_to_rgb, logo_variants, read_json, render_svg

GRID = 24
MARKS_FILE = "logo-marks.json"


def digest(data):
    return hashlib.sha1(data).hexdigest()


def pillow():
    try:
        from PIL import Image
        return Image
    except ImportError:
        return None


def open_image(data):
    """Bytes of a PNG, JPG or SVG -> RGBA image no larger than 480px, plus the original (width, height). None if it can't be read."""
    Image = pillow()
    if not Image:
        return None
    if data[:512].lstrip()[:5].lower() in (b"<?xml", b"<svg ") or b"<svg" in data[:2048]:
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "x.png")
            if not render_svg(data.decode("utf-8", "replace"), out, 480):
                return None
            with open(out, "rb") as fh:
                data = fh.read()
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.size[0] * im.size[1] > 120_000_000:
                return None
            size = im.size
            im = im.convert("RGBA")
            im.thumbnail((480, 480))
            return im, size
    except Exception:   # damaged, or a format Pillow doesn't know (EMF, WMF)
        return None


def describe(im):
    """Shape, proportions and main colours of the thing drawn on a transparent or plain background."""
    from PIL import Image, ImageChops
    alpha = im.getchannel("A")
    if alpha.getextrema()[0] < 40:
        mask = alpha
    else:
        rgb = im.convert("RGB")
        corner = rgb.getpixel((0, 0))
        diff = ImageChops.difference(rgb, Image.new("RGB", rgb.size, corner)).convert("L")
        mask = diff.point(lambda v: 255 if v > 24 else 0)
    box = mask.point(lambda v: 255 if v > 60 else 0).getbbox()
    if not box or box[2] - box[0] < 8 or box[3] - box[1] < 8:
        return None
    part = mask.crop(box)
    grid = list(part.resize((GRID, GRID), Image.BOX).tobytes())
    solid, rgb, counts, total = part.tobytes(), im.crop(box).convert("RGB").tobytes(), {}, 0
    for i, cover in enumerate(solid):
        if cover > 230:
            px = tuple(rgb[3 * i:3 * i + 3])
            key = tuple(c // 12 for c in px)
            n, first = counts.get(key, (0, px))
            counts[key] = (n + 1, first)
            total += 1
    top = sorted(counts.values(), key=lambda t: -t[0])[:4]
    colours = ["#{:02X}{:02X}{:02X}".format(*px) for n, px in top if total and n / total >= .06]
    return {"aspect": round((box[2] - box[0]) / (box[3] - box[1]), 4), "grid": grid, "colours": colours}


def build(pack):
    """One mark per logo file. Files that can't be drawn here still get their checksum."""
    out = []
    for v in logo_variants(pack):
        path = pack.path(v["file"])
        if not os.path.exists(path):
            continue
        with open(path, "rb") as fh:
            data = fh.read()
        mark = {"id": v["id"], "sha1": digest(data)}
        got = open_image(data)
        if got:
            mark.update(describe(got[0]) or {})
        out.append(mark)
    return out


def load(pack):
    path = pack.path(MARKS_FILE)
    return read_json(path) if os.path.exists(path) else build(pack)


def difference(a, b):
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def far(a, b):
    return max(abs(x - y) for x, y in zip(hex_to_rgb(a), hex_to_rgb(b)))


def recognise(data, marks):
    """Which logo is this? Returns None, or {"id", "aspect", "stretched", "recoloured", "flipped", "colours"}.

    aspect is how the picture itself is proportioned, before anybody resizes it in a document.
    """
    same = next((m for m in marks if m["sha1"] == digest(data)), None)
    if same and "grid" not in same:
        return {"id": same["id"], "aspect": same.get("aspect"), "stretched": False, "recoloured": False, "flipped": False, "colours": []}
    shaped = [m for m in marks if m.get("grid")]
    got = open_image(data) if shaped else None
    seen = describe(got[0]) if got else None
    if not seen:
        return None
    mirror = [v for r in range(GRID) for v in reversed(seen["grid"][r * GRID:(r + 1) * GRID])]
    best = None
    for m in shaped:
        for grid, flipped in ((seen["grid"], False), (mirror, True)):
            d = difference(grid, m["grid"])
            # Several versions share one shape. Prefer the one with the same colours.
            strange = sum(1 for c in seen["colours"] if all(far(c, k) > 40 for k in m["colours"]))
            key = (round(d / 6), flipped, strange, d)
            if best is None or key < best[0]:
                best = (key, m, d, flipped, strange)
    _, m, d, flipped, strange = best
    if d > 26:
        return None
    ratio = seen["aspect"] / m["aspect"]
    if not .4 < ratio < 2.5:   # the shape only looks alike because both were squeezed onto the same grid
        return None
    return {"id": m["id"], "aspect": m["aspect"], "stretched": not .94 < ratio < 1.06, "recoloured": bool(strange),
            "flipped": flipped, "colours": seen["colours"]}
