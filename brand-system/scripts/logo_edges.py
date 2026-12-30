#!/usr/bin/env python3
"""Find the two causes of a thin line around a logo's shapes: wrong edge pixels in a picture, and hidden blocks in an SVG.

Pictures: a logo taken out of a PDF is a colour picture plus a separate transparency layer. Where that layer reaches
a pixel further than the colour, half-transparent black pixels are left along the edge. Needs Pillow.

SVG: two colours stacked edge to edge look fine in a design tool. On a screen the edges rarely land on whole pixels, so
both blocks are drawn half transparent there and the lower one shines through as a thin line, often dark on light.
Rectangles are looked at, as <rect> or as part of a path, because that is where a line is seen.
"""
import base64
import io
import re
import xml.etree.ElementTree as ET

SKIP = {"defs", "clipPath", "mask", "symbol", "pattern", "marker", "title", "desc", "style", "metadata"}
ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"


def _multiply(m, n):
    a, b, c, d, e, f = m
    g, h, i, j, k, l = n
    return (a * g + c * h, b * g + d * h, a * i + c * j, b * i + d * j, a * k + c * l + e, b * k + d * l + f)


def _matrix(text):
    """The transform attribute as one matrix, or None for a rotation or skew."""
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in re.findall(NUM, args)]
        if name == "translate" and v:
            n = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale" and v:
            n = (v[0], 0, 0, v[-1], 0, 0)
        elif name == "matrix" and len(v) == 6 and not v[1] and not v[2]:
            n = tuple(v)
        else:
            return None
        m = _multiply(m, n)
    return m


def _subpaths(d):
    """Corner points of each closed part of a path that only has straight lines."""
    tokens = re.findall(rf"[A-Za-z]|{NUM}", d)
    x = y = sx = sy = 0.0
    points, straight, cmd, i = [], True, None, 0
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd, i = tokens[i], i + 1
        kind = (cmd or "").upper()
        n = ARGS.get(kind)
        if n is None or (n == 0 and i < len(tokens) and not tokens[i].isalpha()):
            return
        try:
            v = [float(t) for t in tokens[i:i + n]]
        except ValueError:
            return
        if len(v) < n:
            return
        i += n
        rel = cmd.islower()
        if kind == "Z":
            if straight:
                yield points
            x, y, points, straight = sx, sy, [(sx, sy)], True
            continue
        if kind == "H":
            x = v[0] + (x if rel else 0)
        elif kind == "V":
            y = v[0] + (y if rel else 0)
        else:
            x, y = v[-2] + (x if rel else 0), v[-1] + (y if rel else 0)
        if kind == "M":
            if straight and len(points) > 3:   # a filled part closes by itself
                yield points
            sx, sy, points, straight = x, y, [(x, y)], True
            cmd = "l" if rel else "L"          # more pairs after a move are lines
        else:
            points.append((x, y))
            straight = straight and kind in "LHV"
    if straight and len(points) > 3:
        yield points


def _box(points):
    """(left, top, right, bottom) when the points are the four sides of an upright rectangle."""
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    near = min(x1 - x0, y1 - y0) * .002
    if near <= 0:
        return None
    corners = set()
    for x, y in points:
        h, v = ("l" if x - x0 <= near else "r" if x1 - x <= near else ""), ("t" if y - y0 <= near else "b" if y1 - y <= near else "")
        if not h or not v:
            return None
        corners.add(h + v)
    # Each side runs along one edge, never across
    loop = points + points[:1]
    if any(abs(a[0] - b[0]) > near and abs(a[1] - b[1]) > near for a, b in zip(loop, loop[1:])):
        return None
    return (x0, y0, x1, y1) if len(corners) == 4 else None


def blocks(svg):
    """[(colour, box)] of the plain rectangles in the drawing, lowest first."""
    try:
        root = ET.fromstring(svg)
    except ET.ParseError:
        return []
    css = "".join(e.text or "" for e in root.iter() if e.tag.split("}")[-1] == "style")
    classes = {}
    for names, body in re.findall(r"([^{}]+)\{([^}]*)\}", css):
        fill = re.search(r"(?:^|;)\s*fill\s*:\s*([^;]+)", body)
        for name in re.findall(r"\.([\w-]+)", names):
            if fill:
                classes[name] = fill.group(1).strip()
    found = []

    def walk(el, fill, m):
        tag = el.tag.split("}")[-1]
        if tag in SKIP:
            return
        own = re.search(r"(?:^|;)\s*fill\s*:\s*([^;]+)", el.get("style") or "")
        fill = own.group(1).strip() if own else next((classes[c] for c in (el.get("class") or "").split() if c in classes), el.get("fill") or fill)
        t = _matrix(el.get("transform"))
        if t is None or (tag == "svg" and el is not root):   # turned, or with its own scale: not compared
            return
        m = _multiply(m, t)
        corners = []
        if tag == "rect":
            try:
                x, y, w, h = (float(el.get(k) or 0) for k in ("x", "y", "width", "height"))
                if not float(el.get("rx") or 0) and not float(el.get("ry") or 0):
                    corners = [[(x, y), (x + w, y), (x + w, y + h), (x, y + h)]]
            except ValueError:
                pass
        elif tag == "path":
            corners = list(_subpaths(el.get("d") or ""))
        elif tag == "polygon":
            v = [float(n) for n in re.findall(NUM, el.get("points") or "")]
            corners = [list(zip(v[::2], v[1::2]))]
        for points in corners if fill.lower() not in ("none", "transparent") else []:
            box = _box([(m[0] * px + m[4], m[3] * py + m[5]) for px, py in points]) if points else None
            if box:
                found.append((_hex(fill), box))
        for child in el:
            walk(child, fill, m)
    walk(root, "#000000", (1, 0, 0, 1, 0, 0))
    return found


def _hex(c):
    c = {"black": "#000000", "white": "#FFFFFF"}.get(c.lower(), c).upper()
    return "#" + "".join(x * 2 for x in c[1:]) if re.fullmatch(r"#[0-9A-F]{3}", c) else c


def hidden_blocks(svg):
    """[(colour underneath, colour on top)] for blocks that lie under another block with the same edges."""
    out, all_blocks = [], blocks(svg)
    for i, (low, a) in enumerate(all_blocks):
        for high, b in all_blocks[i + 1:]:
            near = min(b[2] - b[0], b[3] - b[1]) * .02
            if low != high and all(abs(p - q) <= near for p, q in zip(a, b)) and (low, high) not in out:
                out.append((low, high))
    return out


# ------------------------------------------------------------------ pictures

def wrong_edge_pixels(im):
    """{(x, y): (its colour, the shape's colour)} for half-transparent edge pixels that don't take their colour from the shape.

    A smooth edge has the colour of the shape it belongs to, only more transparent. Pixels are left alone when they
    match the shape, when they sit between two shapes, or when they are part of a shadow, which fades out over more pixels.
    """
    im = im.convert("RGBA")
    w, h = im.size
    px, alpha = im.load(), im.getchannel("A").tobytes()
    found = {}
    for hit in re.finditer(rb"[\x14-\xf0]", alpha):
        y, x = divmod(hit.start(), w)

        def a(dx, dy):
            return alpha[(y + dy) * w + x + dx] if 0 <= x + dx < w and 0 <= y + dy < h else 0
        inward = next(((dx, dy) for dx, dy in ((-1, 0), (0, -1), (1, 0), (0, 1)) if a(dx, dy) >= 250 and a(-dx, -dy) <= 8), None)
        if not inward:
            continue
        near = [px[x + dx, y + dy][:3] for dy in (-2, -1, 0, 1, 2) for dx in (-2, -1, 0, 1, 2) if a(dx, dy) >= 250]
        c = px[x, y][:3]
        if any(v < min(n[i] for n in near) - 60 or v > max(n[i] for n in near) + 60 for i, v in enumerate(c)):
            found[x, y] = (c, px[x + inward[0], y + inward[1]][:3])
    return found


def clean_edges(im):
    """A copy with the shape's own colour in those pixels. The outline and its smoothness stay exactly as they were."""
    out = im.convert("RGBA")
    px = out.load()
    for (x, y), (_, shape) in wrong_edge_pixels(im).items():
        px[x, y] = shape + (px[x, y][3],)
    return out


def edge_line(im):
    """(colour of the line, colour of the shape) when wrong edge pixels form a line long enough to see, else None."""
    if "A" not in im.mode and "transparency" not in im.info:
        return None
    found = wrong_edge_pixels(im)
    need = max(12, min(im.size) // 25)
    for dx, dy in ((1, 0), (0, 1)):
        for x, y in found:
            if (x - dx, y - dy) in found:
                continue
            n = 1
            while (x + n * dx, y + n * dy) in found:
                n += 1
            if n >= need:
                return tuple("#%02X%02X%02X" % c for c in found[x + n // 2 * dx, y + n // 2 * dy])
    return None


def picture_edge_line(path):
    """edge_line() for a PNG or WebP file, or for the pictures inside an SVG. None without Pillow or when it can't be read."""
    try:
        from PIL import Image
        if path.lower().endswith(".svg"):
            with open(path, encoding="utf-8", errors="ignore") as fh:
                pictures = [io.BytesIO(base64.b64decode(b)) for b in re.findall(r"data:image/(?:png|webp);base64,([A-Za-z0-9+/=\s]+)", fh.read())]
        elif path.lower().endswith((".png", ".webp")):
            pictures = [path]
        else:
            return None
        return next((line for p in pictures for line in [edge_line(Image.open(p))] if line), None)
    except (ImportError, OSError, ValueError):
        return None
