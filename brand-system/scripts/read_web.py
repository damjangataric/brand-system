"""Read what a web page, PDF or image shows. Used by check_file.py.

Web pages: with a Chromium on the machine the page is opened (without internet) and the real, visible colours, fonts and sizes
are read. Without one, the values written in the code are read. PDFs give fonts and text; images only an approximate palette.
"""
import base64
import colorsys
import html
import os
import re
import tempfile
import urllib.parse

import browser
from read_office import Facts, short

NAMED = {"black": "#000000", "white": "#FFFFFF", "red": "#FF0000", "green": "#008000", "blue": "#0000FF", "yellow": "#FFFF00", "orange": "#FFA500",
         "purple": "#800080", "pink": "#FFC0CB", "gray": "#808080", "grey": "#808080", "silver": "#C0C0C0", "navy": "#000080", "teal": "#008080",
         "maroon": "#800000", "lime": "#00FF00", "aqua": "#00FFFF", "cyan": "#00FFFF", "magenta": "#FF00FF", "fuchsia": "#FF00FF", "olive": "#808000",
         "brown": "#A52A2A", "gold": "#FFD700", "tomato": "#FF6347", "coral": "#FF7F50", "crimson": "#DC143C", "indigo": "#4B0082", "violet": "#EE82EE"}
COLOUR = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b|\b(?:rgb|hsl)a?\([^()]*\)|(?<![-\w#.])(?:" + "|".join(NAMED) + r")(?![-\w(])", re.I)
STYLE = re.compile(r"(<style\b[^>]*>)(.*?)</style>", re.S | re.I)
SCRIPT = re.compile(r"(<script\b[^>]*>)(.*?)</script>", re.S | re.I)
ATTR = re.compile(r"""\s(style|fill|stroke|stop-color|color|bgcolor)\s*=\s*("[^"]*"|'[^']*')""", re.I)
FONT = re.compile(r"(?<![-\w])(?:font-family|font|--[-\w]*font[-\w]*)\s*:\s*([^;{}]+)", re.I)
GENERIC = {"serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif", "ui-monospace", "ui-rounded", "inherit",
           "initial", "unset", "revert", "-apple-system", "blinkmacsystemfont", "emoji", "math"}


def to_hex(value):
    """CSS colour -> '#RRGGBB', or None when it's see-through or not a plain colour."""
    v = value.strip().lower()
    if v in NAMED:
        return NAMED[v]
    if v.startswith("#"):
        d = v[1:]
        d = "".join(c * 2 for c in d) if len(d) in (3, 4) else d
        return None if len(d) == 8 and int(d[6:], 16) < 13 else "#" + d[:6].upper()
    nums = re.findall(r"-?[\d.]+%?", v)
    if len(nums) < 3:
        return None
    alpha = float(nums[3].rstrip("%")) / (100 if "%" in nums[3] else 1) if len(nums) > 3 else 1
    if alpha < .05:
        return None
    if v.startswith("rgb"):
        rgb = [float(n.rstrip("%")) * (2.55 if "%" in n else 1) for n in nums[:3]]
    else:
        rgb = [c * 255 for c in colorsys.hls_to_rgb(float(nums[0]) % 360 / 360, float(nums[2].rstrip("%")) / 100, float(nums[1].rstrip("%")) / 100)]
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, round(c))) for c in rgb))


def blank(text, pattern):
    """Replace matches with spaces, so positions stay the same."""
    return re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S)


def style_spans(source):
    """(start, end, label) of every piece of the file that holds styles."""
    spans = [(m.start(2), m.end(2), "style") for m in STYLE.finditer(source)]
    clean = blank(blank(blank(source, r"<style\b.*?</style>"), r"<script\b.*?</script>"), r"<!--.*?-->")
    return spans + [(m.start(2) + 1, m.end(2) - 1, m.group(1).lower()) for m in ATTR.finditer(clean)]


def label_of(before, label):
    """(selector, property) that a value belongs to. Plain searches, because a page can hold a whole font inside its styles."""
    last = lambda text, marks: max(text.rfind(c) for c in marks) + 1
    said = before[last(before, "{};"):].partition(":")[0].split()
    brace = before.rfind("{")
    sel = before[last(before[:brace], "{};"):brace] if brace >= 0 else ""
    return " ".join(sel.split()) or label, said[-1] if said else ""


def colour_spots(source):
    """(start, end, hex, label) of every colour in styles, and of six-digit colours in scripts."""
    out = []
    for start, end, label in style_spans(source):
        part = blank(blank(source[start:end], r"/\*.*?\*/"), r"url\([^)]*\)|\"[^\"]*\"|'[^']*'")
        for m in COLOUR.finditer(part):
            before = part[:m.start()]
            if label == "style" and (before.rfind("{") <= before.rfind("}") and "{" in part):
                continue   # a selector such as #fff or .red, not a value
            h = to_hex(m.group(0))
            if h:
                sel, prop = label_of(before, label)
                out.append((start + m.start(), start + m.end(), h, sel + (f", {prop}" if prop else ""), False))
    for m in SCRIPT.finditer(source):
        for c in re.finditer(r"""(?<=["'`])#[0-9a-fA-F]{6}\b""", m.group(2)):
            out.append((m.start(2) + c.start(), m.start(2) + c.end(), c.group(0).upper(), "script", True))
    return out


def font_spots(source):
    """(start, end, family, label) of the first real family in every font declaration."""
    out = []
    for start, end, label in style_spans(source):
        part = blank(source[start:end], r"/\*.*?\*/")
        part = re.sub(r"@font-face\s*\{[^{}]*\}", lambda m: " " * len(m.group(0)), part)
        for m in FONT.finditer(part):
            shorthand = re.match(r"font\s*:", m.group(0), re.I)
            value, at = m.group(1), m.start(1)
            if shorthand:
                size = re.search(r"[\d.]+(?:px|r?em|pt|%|vw)(?:\s*/\s*[\d.]+\w*)?\s+", value)
                if not size:
                    continue
                at += size.end()
                value = value[size.end():]
            first = re.match(r"""\s*("[^"]+"|'[^']+'|[^,"'()]+)""", value)
            if not first or "var(" in value.split(",")[0]:
                continue
            name = first.group(1).strip().strip("\"'")
            if name and name.lower() not in GENERIC and not re.match(r"^[\d.]", name):
                offset = at + first.start(1) + first.group(1).index(name)
                out.append((start + offset, start + offset + len(name), name, label_of(part[:m.start()], label)[0]))
    return out


def text_of(source):
    body = re.sub(r"<(style|script|title)\b.*?</\1>|<!--.*?-->", " ", source, flags=re.S | re.I)
    return [t for t in (" ".join(html.unescape(x).split()) for x in re.split(r"<(?!/?(?:b|i|em|strong|span|a|br|small|sup|sub|mark|u)\b)[^>]*>", body)) for t in [re.sub(r"<[^>]*>", " ", t).strip()] if t]


def local(ref, folder):
    """File a page points to, if it lies in the page's own folder tree or next to it. Never a web address."""
    ref = html.unescape(ref).split("#")[0].split("?")[0]
    if not ref or re.match(r"[a-z][a-z0-9+.-]*:|//", ref, re.I):
        return None
    path = os.path.normpath(os.path.join(folder, urllib.parse.unquote(ref)))
    return path if os.path.isfile(path) else None


def data_of(ref, folder):
    m = re.match(r"data:([\w/+.-]*)((?:;[\w=-]+)*),(.*)", ref, re.S)
    if m:
        try:
            return base64.b64decode(m.group(3)) if "base64" in m.group(2) else urllib.parse.unquote_to_bytes(m.group(3))
        except ValueError:
            return None
    path = local(ref, folder)
    if path and os.path.getsize(path) < 50_000_000:
        with open(path, "rb") as fh:
            return fh.read()
    return None


LOOK = r"""(() => {
  const out = { colours: [], fonts: [], pairs: [], images: [], unseen: 0, canvas: document.querySelectorAll("canvas").length };
  const rgba = c => { const m = c.match(/[\d.]+/g); return m ? m.map(Number) : [0, 0, 0, 0]; };
  const alpha = c => { const m = rgba(c); return m.length > 3 ? m[3] : 1; };
  const name = e => { const id = e.id ? "#" + e.id : ""; const k = typeof e.className === "string" && e.className.trim() ? "." + e.className.trim().split(/\s+/)[0] : ""; return e.tagName.toLowerCase() + (id || k); };
  const behind = (e, x, y, under) => {
    const stack = document.elementsFromPoint(x, y);
    const at = stack.indexOf(e);
    if (under && at < 0) return null;
    for (const el of at >= 0 ? stack.slice(at + (under ? 1 : 0)) : stack) {
      if (el !== e && /^(IMG|CANVAS|VIDEO|SVG|PATH|RECT|CIRCLE|POLYGON|G|IFRAME|OBJECT)$/i.test(el.tagName)) return null;
      const s = getComputedStyle(el);
      if (s.backgroundImage !== "none") return null;
      const a = alpha(s.backgroundColor);
      if (a > .95) return s.backgroundColor;
      if (a > .03) return null;
    }
    return "rgb(255, 255, 255)";
  };
  let left = 4000;
  for (const e of document.querySelectorAll("body, body *")) {
    if (left-- < 0) break;
    const s = getComputedStyle(e), r = e.getBoundingClientRect();
    if (s.display === "none" || s.visibility !== "visible" || +s.opacity < .05 || r.width < 1 || r.height < 1) continue;
    const svg = e.ownerSVGElement || e.tagName.toLowerCase() === "svg";
    const text = [...e.childNodes].filter(n => n.nodeType === 3).map(n => n.data).join(" ").trim();
    if (/^(SCRIPT|STYLE|TEMPLATE|NOSCRIPT)$/.test(e.tagName)) continue;
    if (svg) {
      if (["path", "rect", "circle", "ellipse", "polygon", "polyline", "line", "text", "tspan"].includes(e.tagName)) {
        if (s.fill.startsWith("rgb") && alpha(s.fill) > .05 && !/^(line|polyline)$/.test(e.tagName)) out.colours.push([s.fill, text ? "text" : "drawing", name(e), text, null]);
        if (s.stroke.startsWith("rgb") && alpha(s.stroke) > .05) out.colours.push([s.stroke, "drawing", name(e), "", null]);
        if (text) out.fonts.push([s.fontFamily, name(e), text]);
      }
      continue;
    }
    if (alpha(s.backgroundColor) > .05) out.colours.push([s.backgroundColor, "background", name(e), "", null]);
    for (const side of ["Top", "Right", "Bottom", "Left"])
      if (parseFloat(s["border" + side + "Width"]) > 0 && s["border" + side + "Style"] !== "none" && alpha(s["border" + side + "Color"]) > .05) { out.colours.push([s["border" + side + "Color"], "border", name(e), "", null]); break; }
    if (text && alpha(s.color) > .05) {
      const range = document.createRange();
      const node = [...e.childNodes].find(n => n.nodeType === 3 && n.data.trim());
      range.selectNodeContents(node);
      const b = range.getBoundingClientRect();
      const bg = b.width ? behind(e, b.x + Math.min(b.width / 2, 40), b.y + b.height / 2) : null;
      out.colours.push([s.color, "text", name(e), text, bg]);
      out.fonts.push([s.fontFamily, name(e), text]);
      if (bg && alpha(s.color) > .95) out.pairs.push([s.color, bg, parseFloat(s.fontSize), +s.fontWeight >= 700, name(e), text]); else out.unseen++;
    }
    if (e.tagName === "IMG" && e.naturalWidth) {
      const m = new DOMMatrix(s.transform === "none" ? "" : s.transform);
      out.images.push({ src: e.getAttribute("src"), name: e.alt + " " + (e.getAttribute("src").startsWith("data:") ? "" : e.getAttribute("src")), w: e.clientWidth, h: e.clientHeight, fit: s.objectFit, nw: e.naturalWidth, nh: e.naturalHeight,
        rotation: (Math.atan2(m.b, m.a) * 180 / Math.PI + 360) % 360, flipped: m.a * m.d - m.b * m.c < 0, bg: behind(e, r.x + r.width / 2, r.y + r.height / 2, true), where: name(e) });
    }
  }
  return out;
})()"""


def look(path, width=1280):
    """Open the page and read what is visible. None if there is no browser."""
    try:
        with browser.Page(path, width, 900) as page:
            height = min(12000, max(900, int(page.evaluate("document.documentElement.scrollHeight"))))
            wide = min(4000, max(width, int(page.evaluate("document.documentElement.scrollWidth"))))
            page.send("Emulation.setDeviceMetricsOverride", width=wide, height=height, deviceScaleFactor=1, mobile=False)
            return page.evaluate(LOOK)
    except OSError:
        return None


def read_html(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        source = fh.read()
    facts, folder = Facts("html"), os.path.dirname(os.path.abspath(path))
    for t in text_of(source):
        facts.texts.append((t, "Text"))
    linked = []
    for tag in re.findall(r"<link\b[^>]*>", source, re.I):
        href = re.search(r"""href\s*=\s*["']([^"']+)""", tag, re.I)
        if href and re.search(r"stylesheet", tag, re.I):
            f = local(href.group(1), folder)
            if f:
                linked.append(f)
            else:
                facts.notes.append(f"Styles from {short(href.group(1), 60)} weren't read, because the check doesn't use the internet.")
    seen = look(path)
    facts.count = "opened in a browser" if seen else "read from the code"
    if seen:
        for c, what, where, text, bg in seen["colours"]:
            h = to_hex(c)
            if h:
                facts.colour(h, what, where, short(text), soft=what == "drawing", bg=to_hex(bg) if bg else None)
        for stack, where, text in seen["fonts"]:
            first = stack.split(",")[0].strip().strip("\"'")
            if first.lower() not in GENERIC:
                facts.font(first, where, short(text))
        for fg, bg, size, bold, where, text in seen["pairs"]:
            facts.pair(to_hex(fg), to_hex(bg), size, bold, where, short(text))
        facts.unseen = seen["unseen"]
        for im in seen["images"]:
            data = data_of(im.pop("src"), folder)
            if data:
                if im["fit"] in ("contain", "scale-down", "none", "cover") and im["nw"] and im["nh"]:   # these never stretch: work out the drawn size
                    k = 1 if im["fit"] == "none" else (max if im["fit"] == "cover" else min)(im["w"] / im["nw"], im["h"] / im["nh"])
                    im["w"], im["h"] = im["nw"] * k, im["nh"] * k
                facts.images.append({**im, "bg": to_hex(im["bg"]) if im["bg"] else None, "data": data, "file": "", "cropped": im["fit"] == "cover", "ref": None})
        if seen["canvas"]:
            facts.notes.append("The page draws on a canvas. Look at that part yourself.")
    visible = {c["hex"] for c in facts.colours}
    for file in [None] + linked:
        text = source
        if file:
            with open(file, encoding="utf-8", errors="replace") as fh:
                text = "<style>" + fh.read() + "</style>"
        for _, _, h, label, script in colour_spots(text):
            if h not in visible:
                facts.colour(h, "code", (os.path.basename(file) + ": " if file else "") + label, soft=bool(seen) or script)
        if not seen:
            for _, _, family, label in font_spots(text):
                facts.font(family, label)
    if not seen:
        facts.unseen += 1
        for m in re.finditer(r"""<img\b[^>]*?src\s*=\s*("[^"]*"|'[^']*')[^>]*>""", source, re.I):
            data = data_of(m.group(1)[1:-1], folder)
            size = [re.search(rf"""\b{k}\s*=\s*["']?(\d+)""", m.group(0), re.I) for k in ("width", "height")]
            if data:
                facts.images.append({"data": data, "name": "", "file": "", "w": int(size[0].group(1)) if size[0] else None, "h": int(size[1].group(1)) if size[1] else None,
                                     "rotation": 0, "flipped": False, "cropped": False, "bg": None, "where": "img", "ref": None})
    return facts


def read_pdf(path):
    try:
        import pypdf
    except ImportError:
        raise ValueError("reading a PDF needs pypdf (pip install pypdf)")
    facts = Facts("pdf")
    reader = pypdf.PdfReader(path)
    for i, page in enumerate(reader.pages, 1):
        where = f"Page {i}"
        text = page.extract_text() or ""
        if text.strip():
            facts.texts.append((text, where))

        def fonts(res, depth=0):
            res = res.get_object() if res is not None else {}
            for f in (res.get("/Font") or {}).get_object().values() if res.get("/Font") else []:
                name = re.sub(r"^[A-Z]{6}\+", "", str(f.get_object().get("/BaseFont", "")).lstrip("/"))
                if name:
                    facts.font(name, where)
            for x in (res.get("/XObject") or {}).get_object().values() if res.get("/XObject") and depth < 3 else []:
                x = x.get_object()
                if x.get("/Subtype") == "/Form" and x.get("/Resources"):
                    fonts(x["/Resources"], depth + 1)
        fonts(page.get("/Resources"))
    facts.count = f"{len(reader.pages)} page{'s' if len(reader.pages) != 1 else ''}"
    if not facts.texts:
        facts.notes.append("No text could be read, so this PDF is probably a scan or a picture. Wording has to be checked by eye.")
    return facts


def read_image(path):
    from logo_marks import open_image
    with open(path, "rb") as fh:
        got = open_image(fh.read())
    if not got:
        raise ValueError("this image can't be read here (it needs Pillow, and a browser or SVG renderer for SVG files)")
    im, size = got
    facts = Facts("image")
    small = im.convert("RGB")
    small.thumbnail((200, 200))
    flat = small.quantize(12)
    table, total = flat.getpalette(), small.size[0] * small.size[1]
    for n, i in sorted(flat.getcolors() or [], reverse=True):
        if n / total >= .03:
            facts.colour("#{:02X}{:02X}{:02X}".format(*table[3 * i:3 * i + 3]), f"about {round(100 * n / total)}% of the picture", "Picture", soft=True)
    facts.count = f"{size[0]} x {size[1]} px"
    return facts
