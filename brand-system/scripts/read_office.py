"""Read what a PowerPoint or Word file really shows: colours, fonts, text and pictures, with the theme, master, layout and
styles followed the way Office follows them. Standard library only. Used by check_file.py."""
import colorsys
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
PIC = "{http://schemas.openxmlformats.org/drawingml/2006/picture}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
SVG = "{http://schemas.microsoft.com/office/drawing/2016/SVG/main}"
EMU = 9525            # per CSS pixel
LIMIT = 300_000_000   # refuse a part larger than this: no real document has one
PRESET = {"black": "000000", "white": "FFFFFF", "red": "FF0000", "green": "008000", "blue": "0000FF", "yellow": "FFFF00", "gray": "808080", "grey": "808080"}
HIGHLIGHT = {"yellow": "FFFF00", "green": "00FF00", "cyan": "00FFFF", "magenta": "FF00FF", "blue": "0000FF", "red": "FF0000", "darkBlue": "000080",
             "darkCyan": "008080", "darkGreen": "008000", "darkMagenta": "800080", "darkRed": "800000", "darkYellow": "808000",
             "darkGray": "808080", "lightGray": "C0C0C0", "black": "000000", "white": "FFFFFF"}


WORD_SLOTS = {"text1": "dk1", "dark1": "dk1", "background1": "lt1", "light1": "lt1", "text2": "dk2", "dark2": "dk2", "background2": "lt2", "light2": "lt2",
              "hyperlink": "hlink", "followedHyperlink": "folHlink"}


def chart_colours(root, scheme):
    """The colours a chart shows: [(colour, from this file's own theme?)]. Series without a colour of their own take the theme's accents in turn."""
    out = [(c, bool(c["via"])) for n in root.iter(f"{A}solidFill") for c in [scheme.colour(n)] if c]
    style = root.find(f"{C}style")
    k = (int(style.get("val", 2)) - 1) % 8 if style is not None else 1    # 1 = every accent, 2 to 7 = shades of one, 0 = greys
    for group in root.iter():
        series = group.findall(f"{C}ser") if group.tag.startswith(C) else []
        vary = group.find(f"{C}varyColors")
        for n, ser in enumerate(series):
            fill = ser.find(f"{C}spPr")
            if k == 0 or fill is not None and (fill.find(f"{A}solidFill") is not None or fill.find(f"{A}ln/{A}solidFill") is not None or fill.find(f"{A}gradFill") is not None):
                continue
            own = {int(p.find(f"{C}idx").get("val")) for p in ser.findall(f"{C}dPt") if p.find(f"{C}spPr") is not None and p.find(f"{C}idx") is not None}
            count = ser.find(f".//{C}cat//{C}ptCount")
            points = int(count.get("val")) if count is not None else 1
            idx = ser.find(f"{C}idx")
            first = int(idx.get("val")) if idx is not None else n
            turns = [i for i in range(points) if i not in own] if len(series) == 1 and vary is not None and vary.get("val") == "1" else [first]
            for i in turns:
                slot = f"accent{(i % 6 if k == 1 else k - 2) + 1}"
                hexa = scheme.colours.get(slot)
                if hexa:
                    out.append(({"hex": "#" + hexa.upper(), "base": "#" + hexa.upper(), "via": slot}, True))
    seen, once = set(), []
    for c, own in out:
        if c["hex"] not in seen:
            seen.add(c["hex"])
            once.append((c, own))
    return once


class Facts:
    """What a file shows, in one form for every format.

    colours: {hex, base, what, where, text, via, soft, bg}   base is the theme colour before a tint; bg is the colour behind text, if known
    fonts:   {family, where, text, via, soft}
    pairs:   {fg, bg, size, bold, where, text}               text whose background is known
    images:  {data, name, w, h, rotation, flipped, cropped, bg, where, ref}
    texts:   (text, where)
    """

    def __init__(self, kind):
        self.kind, self.colours, self.fonts, self.pairs, self.images, self.texts, self.notes = kind, [], [], [], [], [], []
        self.unseen = 0       # text over a picture or gradient: contrast has to be judged by eye
        self.theme = {}       # theme slot -> hex
        self.theme_fonts = {}

    def colour(self, hexa, what, where, text="", via="", base=None, soft=False, bg=None):
        self.colours.append({"hex": hexa, "base": base or hexa, "what": what, "where": where, "text": text, "via": via, "soft": soft, "bg": bg})

    def font(self, family, where, text="", via="", soft=False):
        self.fonts.append({"family": family, "where": where, "text": text, "via": via, "soft": soft})

    def pair(self, fg, bg, size, bold, where, text):
        if bg:
            self.pairs.append({"fg": fg, "bg": bg, "size": size, "bold": bold, "where": where, "text": text})
        else:
            self.unseen += 1


def short(text, n=48):
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n - 1].rstrip() + "…"


class Package:
    def __init__(self, path):
        self.z = zipfile.ZipFile(path)
        self.names = set(self.z.namelist())

    def data(self, name):
        if self.z.getinfo(name).file_size > LIMIT:
            raise ValueError(f"{name} is too large to check")
        return self.z.read(name)

    def xml(self, name):
        return ET.fromstring(self.data(name)) if name in self.names else None

    def rels(self, part):
        """{rId: (type, part name)} of the files a part uses."""
        folder, base = posixpath.split(part)
        root = self.xml(f"{folder}/_rels/{base}.rels".lstrip("/"))
        out = {}
        for r in root if root is not None else []:
            if r.get("TargetMode") != "External":
                t = r.get("Target", "")
                out[r.get("Id")] = (r.get("Type", "").rsplit("/", 1)[-1], t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(folder, t)))
        return out

    def related(self, part, kind):
        return [t for k, t in self.rels(part).values() if k == kind]


# ---------------------------------------------------------------- colour

def modify(hexa, mods):
    """Apply Office's lumMod, lumOff, tint and shade to a colour."""
    r, g, b = (int(hexa[i:i + 2], 16) / 255 for i in (0, 2, 4))
    for name, val in mods:
        if name in ("lumMod", "lumOff", "satMod"):
            h, l, s = colorsys.rgb_to_hls(r, g, b)
            if name == "lumMod":
                l = min(1, l * val)
            elif name == "lumOff":
                l = max(0, min(1, l + val))
            else:
                s = min(1, s * val)
            r, g, b = colorsys.hls_to_rgb(h, l, s)
        elif name == "tint":
            r, g, b = (c * val + (1 - val) for c in (r, g, b))
        elif name == "shade":
            r, g, b = (c * val for c in (r, g, b))
    return "{:02X}{:02X}{:02X}".format(*(round(max(0, min(1, c)) * 255) for c in (r, g, b)))


def theme_of(root):
    colours, fonts = {}, {}
    if root is None:
        return colours, fonts
    scheme = root.find(f".//{A}clrScheme")
    for slot in scheme if scheme is not None else []:
        node = next(iter(slot), None)
        if node is not None:
            colours[slot.tag.replace(A, "")] = (node.get("lastClr") or node.get("val") or "000000").upper()
    for key, tag in (("mj", "majorFont"), ("mn", "minorFont")):
        f = root.find(f".//{A}{tag}/{A}latin")
        if f is not None and f.get("typeface"):
            fonts[key] = f.get("typeface")
    return colours, fonts


class Scheme:
    """A theme seen through a colour map (bg1 -> lt1, tx1 -> dk1 and so on)."""

    def __init__(self, colours, fonts, cmap=None):
        self.colours, self.fonts = colours, fonts
        self.map = {"bg1": "lt1", "tx1": "dk1", "bg2": "lt2", "tx2": "dk2", **(cmap or {})}

    def colour(self, node):
        """First colour inside a node -> {hex, base, via, alpha}, or None."""
        for el in node if node is not None else []:
            tag = el.tag.replace(A, "")
            via, base = "", None
            if tag == "srgbClr":
                base = el.get("val", "").upper()
            elif tag == "schemeClr":
                slot = self.map.get(el.get("val"), el.get("val"))
                base, via = self.colours.get(slot), slot
            elif tag == "sysClr":
                base = (el.get("lastClr") or "000000").upper()
            elif tag == "prstClr":
                base = PRESET.get(el.get("val"))
            if not base or not re.fullmatch("[0-9A-F]{6}", base):
                continue
            mods, alpha = [], 1.0
            for m in el:
                name, val = m.tag.replace(A, ""), m.get("val")
                if val and val.lstrip("-").isdigit():
                    if name == "alpha":
                        alpha = int(val) / 100000
                    else:
                        mods.append((name, int(val) / 100000))
            return {"hex": "#" + modify(base, mods), "base": "#" + base, "via": via, "alpha": alpha}
        return None

    def font(self, name):
        """(family, slot) of a typeface that may point to the theme, such as +mj-lt."""
        if name and name.startswith("+"):
            slot = name[1:3]
            return self.fonts.get(slot), slot
        return name, ""


# ---------------------------------------------------------------- PowerPoint

def fill_of(props, scheme):
    """What fills a shape: ("solid", colour), ("picture", None), ("none", None) or None when nothing is said here."""
    if props is None:
        return None
    for el in props:
        tag = el.tag.replace(A, "").replace(P, "")
        if tag == "solidFill":
            c = scheme.colour(el)
            return ("solid", c) if c else None
        if tag in ("gradFill", "blipFill", "pattFill"):
            return ("picture", None)
        if tag == "noFill":
            return ("none", None)
    return None


class Slide:
    def __init__(self, deck, facts, part, label):
        self.deck, self.facts, self.part, self.label = deck, facts, part, label
        pk = deck.pk
        self.root = pk.xml(part)
        self.rels = pk.rels(part)
        self.layout = (pk.related(part, "slideLayout") or [None])[0] if "/slides/" in part else None
        self.master = (pk.related(self.layout, "slideMaster") or [None])[0] if self.layout else (pk.related(part, "slideMaster") or [part])[0]
        self.scheme = deck.scheme(self.master, self.root)
        self.layers = []

    def holder(self, sp):
        """The same placeholder in the layout and the master, nearest first."""
        ph = sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
        if ph is None:
            return None, []
        kind, idx, found = ph.get("type", "body" if ph.get("idx") else "obj"), ph.get("idx"), []
        for part in (self.layout, self.master):
            if not part:
                continue
            want = {"ctrTitle": "title", "subTitle": "body", "obj": "body"}.get(kind, kind) if part == self.master else kind
            hit = None
            for other in self.deck.xml(part).iter(f"{P}sp"):
                o = other.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
                if o is None:
                    continue
                if part != self.master and idx is not None and o.get("idx") == idx:
                    hit = other
                    break
                if hit is None and o.get("type", "body" if part == self.master else "obj") == want:
                    hit = other
            if hit is not None:
                found.append(hit)
        return kind, found

    def background(self):
        for part in (self.part, self.layout, self.master):
            bg = self.deck.xml(part).find(f"{P}cSld/{P}bg") if part else None
            if bg is None:
                continue
            props, ref = bg.find(f"{P}bgPr"), bg.find(f"{P}bgRef")
            if props is not None:
                f = fill_of(props, self.scheme)
                return f if f else ("picture", None)
            if ref is not None:
                c = self.scheme.colour(ref)
                return ("solid", c) if c and ref.get("idx") in ("0", "1000", "1001") else ("picture", None)
        c = self.scheme.colours.get(self.scheme.map["bg1"], "FFFFFF")
        return ("solid", {"hex": "#" + c, "base": "#" + c, "via": self.scheme.map["bg1"], "alpha": 1})

    def behind(self, rect):
        """Colour behind the middle of a box, or None if a picture, a gradient or something see-through is there."""
        if rect:
            x, y = rect[0] + rect[2] / 2, rect[1] + rect[3] / 2
            for (lx, ly, lw, lh), kind, hexa in reversed(self.layers):
                if lx <= x <= lx + lw and ly <= y <= ly + lh:
                    return hexa if kind == "solid" else None
        kind, c = self.background()
        return c["hex"] if kind == "solid" else None

    def read(self):
        kind, c = self.background()
        if c and "/slides/" in self.part:
            self.facts.colour(c["hex"], "background", self.label, via=c["via"], base=c["base"])
        if self.layout and self.root.get("showMasterSp") != "0":
            for part in ([self.master] if self.deck.xml(self.layout).get("showMasterSp") != "0" else []) + [self.layout]:
                other = Slide(self.deck, self.facts, part, "Master" if part == self.master else f"Layout '{self.deck.title(part)}'")
                other.scheme, other.quiet = self.scheme, part in self.deck.seen
                self.deck.seen.add(part)
                other.layers = self.layers
                other.tree(other.root.find(f"{P}cSld/{P}spTree"), placeholders=False)
        self.tree(self.root.find(f"{P}cSld/{P}spTree"))

    quiet = False   # shapes of a layout already reported: still needed as a background, but not again as findings

    def tree(self, node, frame=(1, 1, 0, 0, 0), placeholders=True):
        for el in node if node is not None else []:
            tag = el.tag
            if tag == f"{MC}AlternateContent":
                self.tree(el.find(f"{MC}Choice"), frame, placeholders)
            elif tag == f"{P}grpSp":
                self.tree(el, self.group(el, frame), placeholders)
            elif tag in (f"{P}sp", f"{P}cxnSp"):
                self.shape(el, frame, placeholders)
            elif tag == f"{P}pic":
                self.picture(el, frame)
            elif tag == f"{P}graphicFrame":
                self.graphic(el, frame)

    @staticmethod
    def group(el, frame):
        sx, sy, ox, oy, rot = frame
        x = el.find(f"{P}grpSpPr/{A}xfrm")
        if x is None or x.find(f"{A}chExt") is None or x.find(f"{A}ext") is None:
            return frame
        num = lambda tag, a, b: tuple(int(x.find(A + tag).get(k)) for k in (a, b))
        (offx, offy), (ew, eh), (cx, cy), (cw, ch) = num("off", "x", "y"), num("ext", "cx", "cy"), num("chOff", "x", "y"), num("chExt", "cx", "cy")
        gx, gy = (ew / cw if cw else 1), (eh / ch if ch else 1)
        return sx * gx, sy * gy, ox + sx * (offx - cx * gx), oy + sy * (offy - cy * gy), rot + int(x.get("rot", 0)) / 60000

    @staticmethod
    def rect(xfrm, frame):
        if xfrm is None or xfrm.find(f"{A}ext") is None or xfrm.find(f"{A}off") is None:
            return None
        sx, sy, ox, oy, _ = frame
        off, ext = xfrm.find(f"{A}off"), xfrm.find(f"{A}ext")
        return ox + sx * int(off.get("x")), oy + sy * int(off.get("y")), sx * int(ext.get("cx")), sy * int(ext.get("cy"))

    def where(self, el):
        n = el.find(f".//{P}cNvPr")
        return f"{self.label}, '{short(n.get('name', ''), 40)}'" if n is not None and n.get("name") else self.label

    def note(self, c, what, el, text="", bg=None):
        if c and not self.quiet and c["alpha"] > .05:
            self.facts.colour(c["hex"], what, self.where(el), text, c["via"], c["base"], bg=bg)

    def shape(self, el, frame, placeholders):
        kind, chain = self.holder(el)
        if kind and not placeholders:
            return
        props, style = el.find(f"{P}spPr"), el.find(f"{P}style")
        xf = props.find(f"{A}xfrm") if props is not None else None
        rect = self.rect(xf, frame) or next((r for h in chain for r in [self.rect(h.find(f"{P}spPr/{A}xfrm"), (1, 1, 0, 0, 0))] if r), None)
        fill = fill_of(props, self.scheme) or next((f for h in chain for f in [fill_of(h.find(f"{P}spPr"), self.scheme)] if f), None)
        if fill is None and style is not None and style.find(f"{A}fillRef") is not None and style.find(f"{A}fillRef").get("idx") != "0":
            c = self.scheme.colour(style.find(f"{A}fillRef"))
            fill = ("solid", c) if c else None
        if fill and fill[0] == "solid":
            self.note(fill[1], "fill", el)
        line = props.find(f"{A}ln") if props is not None else None
        lf = fill_of(line, self.scheme)
        if lf is None and style is not None and style.find(f"{A}lnRef") is not None and style.find(f"{A}lnRef").get("idx") != "0":
            c = self.scheme.colour(style.find(f"{A}lnRef"))
            lf = ("solid", c) if c else None
        if lf and lf[0] == "solid":
            self.note(lf[1], "line", el)
        body = el.find(f"{P}txBody")
        own = None
        if fill and fill[0] != "none":
            see_through = fill[0] == "solid" and fill[1]["alpha"] < .95
            own = ("picture", None) if see_through else (fill[0], fill[1]["hex"] if fill[1] else None)
        if body is not None and (kind not in ("sldNum", "dt", "ftr") or placeholders):
            bg = (own[1] if own[0] == "solid" else None) if own else self.behind(rect)
            self.text(body, el, kind, chain, style, bg)
        if own and rect:
            self.layers.append((rect, own[0], own[1]))

    def text(self, body, el, kind, chain, style, bg, cell=False):
        master = self.deck.xml(self.master)
        group = "titleStyle" if kind in ("title", "ctrTitle") else "bodyStyle" if kind else "otherStyle"
        styles = [body.find(f"{A}lstStyle")] + [h.find(f"{P}txBody/{A}lstStyle") for h in chain]
        last = [master.find(f"{P}txStyles/{P}{group}")] + ([self.deck.defaults] if not kind else [])
        ref = style.find(f"{A}fontRef") if style is not None else None
        for para in body.findall(f"{A}p"):
            ppr = para.find(f"{A}pPr")
            lvl = f"{A}lvl{int(ppr.get('lvl', 0)) + 1 if ppr is not None else 1}pPr/{A}defRPr"
            near = [s.find(lvl) for s in styles if s is not None]
            far = [s.find(lvl) for s in last if s is not None]
            whole = "".join(t.text or "" for t in para.iter(f"{A}t"))
            if whole.strip() and not self.quiet:
                self.facts.texts.append((whole, self.where(el)))
            for run in list(para.findall(f"{A}r")) + list(para.findall(f"{A}fld")):
                said = run.findtext(f"{A}t") or ""
                if not said.strip() or self.quiet:
                    continue
                props = [x for x in [run.find(f"{A}rPr")] + near if x is not None]
                lower = [x for x in far if x is not None]
                c = next((c for x in props for c in [self.run_colour(x)] if c), None)
                c = c or (self.scheme.colour(ref) if ref is not None else None) or next((c for x in lower for c in [self.run_colour(x)] if c), None)
                known = c is not None
                if not c:
                    h = "#" + self.scheme.colours.get(self.scheme.map["tx1"], "000000")
                    c = {"hex": h, "base": h, "via": self.scheme.map["tx1"], "alpha": 1}
                family = next((x.find(f"{A}latin").get("typeface") for x in props if x.find(f"{A}latin") is not None), None)
                if not family and ref is not None and ref.get("idx") in ("major", "minor"):
                    family = "+mj-lt" if ref.get("idx") == "major" else "+mn-lt"
                family = family or next((x.find(f"{A}latin").get("typeface") for x in lower if x.find(f"{A}latin") is not None), "+mn-lt")
                family, slot = self.scheme.font(family)
                attr = lambda name: next((x.get(name) for x in props + lower if x.get(name)), None)
                size, bold = int(attr("sz") or 1800) / 100 * 4 / 3, attr("b") in ("1", "true")
                self.note(c, "text", el, short(said), bg)
                if family:
                    self.facts.font(family, self.where(el), short(said), slot)
                if not cell or (known and bg):   # a table style can colour a cell in ways that aren't written in the slide
                    self.facts.pair(c["hex"], bg if c["alpha"] > .95 else None, size, bold, self.where(el), short(said))

    def run_colour(self, props):
        f = fill_of(props, self.scheme)
        return f[1] if f and f[0] == "solid" else None

    def picture(self, el, frame):
        rect = self.rect(el.find(f"{P}spPr/{A}xfrm"), frame)
        blip = el.find(f"{P}blipFill/{A}blip")
        if blip is not None and not self.quiet:
            xf = el.find(f"{P}spPr/{A}xfrm")
            crop = el.find(f"{P}blipFill/{A}srcRect")
            svg = blip.find(f".//{SVG}svgBlip")
            rid = (svg.get(f"{R}embed") if svg is not None else None) or blip.get(f"{R}embed")
            _, target = self.rels.get(rid, (None, None))
            if target in self.deck.pk.names and rect:
                n = el.find(f"{P}nvPicPr/{P}cNvPr")
                rot = (int(xf.get("rot", 0)) / 60000 + frame[4]) % 360
                self.facts.images.append({"data": self.deck.pk.data(target), "name": f"{n.get('name', '')} {n.get('descr', '')}", "file": target, "w": rect[2] / EMU, "h": rect[3] / EMU,
                                          "rotation": rot, "flipped": xf.get("flipH") == "1" or xf.get("flipV") == "1",
                                          "cropped": crop is not None and any(abs(int(crop.get(k, 0))) > 1500 for k in "ltrb"),
                                          "bg": self.behind(rect), "where": self.where(el), "ref": {"part": self.part, "id": n.get("id"), "sx": frame[0], "sy": frame[1]}})
        if rect:
            self.layers.append((rect, "picture", None))

    def graphic(self, el, frame):
        table = el.find(f".//{A}tbl")
        rect = self.rect(el.find(f"{P}xfrm"), frame)
        if table is not None:
            for cell in table.iter(f"{A}tc"):
                f = fill_of(cell.find(f"{A}tcPr"), self.scheme)
                if f and f[0] == "solid":
                    self.note(f[1], "table cell", el)
                body = cell.find(f"{A}txBody")
                if body is not None:
                    self.text(body, el, None, [], None, f[1]["hex"] if f and f[0] == "solid" else None, cell=True)
        elif not self.quiet:
            for rid in [n.get(f"{R}id") for n in el.iter(f"{C}chart")] + [v for n in el.iter() for k, v in n.attrib.items() if k == f"{R}dm"]:
                kind, target = self.rels.get(rid, ("", None))
                if target and "chart" in kind:
                    self.loose(target, el, "chart")
                elif target:
                    for t in self.deck.pk.related(self.part, "diagramDrawing"):
                        self.loose(t, el, "diagram")
        if rect:
            self.layers.append((rect, "picture", None))

    def loose(self, part, el, what):
        """Colours and fonts written inside a chart or a diagram. They may come from another source, so they're only worth a look."""
        root = self.deck.pk.xml(part)
        seen = set()
        if root is not None and what == "chart":   # a chart pasted with its own theme belongs to another file
            foreign = bool(self.deck.pk.related(part, "themeOverride"))
            for c, own in chart_colours(root, self.scheme):
                self.facts.colour(c["hex"], what, self.where(el), via=c["via"], base=c["base"], soft=not own or foreign)
        for node in root.iter() if root is not None else []:
            if node.tag == f"{A}solidFill" and what != "chart":
                c = self.scheme.colour(node)
                if c and c["hex"] not in seen:
                    seen.add(c["hex"])
                    self.facts.colour(c["hex"], what, self.where(el), via=c["via"], base=c["base"], soft=True)
            elif node.tag == f"{A}latin" and node.get("typeface"):
                name, slot = self.scheme.font(node.get("typeface"))
                if name and name not in seen:
                    seen.add(name)
                    self.facts.font(name, self.where(el), via=slot, soft=True)


class Deck:
    def __init__(self, path):
        self.pk, self.parts, self.seen = Package(path), {}, set()
        root = self.pk.xml("ppt/presentation.xml")
        if root is None:
            raise ValueError("this isn't a PowerPoint file")
        self.defaults = root.find(f"{P}defaultTextStyle")
        rels = self.pk.rels("ppt/presentation.xml")
        self.slides = [rels[s.get(f"{R}id")][1] for s in root.iter(f"{P}sldId") if s.get(f"{R}id") in rels]
        self.masters = [t for k, t in rels.values() if k == "slideMaster"]

    def xml(self, part):
        if part not in self.parts:
            self.parts[part] = self.pk.xml(part)
        return self.parts[part]

    def title(self, part):
        c = self.xml(part).find(f"{P}cSld")
        return c.get("name") or "without a name" if c is not None else "without a name"

    def theme(self, master):
        return theme_of(self.pk.xml((self.pk.related(master, "theme") or [""])[0]))

    def scheme(self, master, slide=None):
        cm = self.xml(master).find(f"{P}clrMap")
        over = slide.find(f"{P}clrMapOvr/{A}overrideClrMapping") if slide is not None else None
        cm = over if over is not None else cm
        return Scheme(*self.theme(master), dict(cm.attrib) if cm is not None else None)


def read_pptx(path):
    deck, facts = Deck(path), Facts("pptx")
    if deck.masters:
        facts.theme, facts.theme_fonts = deck.theme(deck.masters[0])
    hidden = 0
    for i, part in enumerate(deck.slides, 1):
        s = Slide(deck, facts, part, f"Slide {i}")
        if s.root.get("show") == "0":
            hidden += 1
        s.read()
    facts.count = f"{len(deck.slides)} slide{'s' if len(deck.slides) != 1 else ''}" + (f", {hidden} hidden" if hidden else "")
    return facts


# ---------------------------------------------------------------- Word

def on(node):
    return node is not None and node.get(f"{W}val", "1") not in ("0", "false", "none")


class Document:
    def __init__(self, path):
        self.pk, self.facts = Package(path), Facts("docx")
        self.main = next((n for n in ("word/document.xml",) if n in self.pk.names), None) or \
            next((t for k, t in self.pk.rels("").values() if k == "officeDocument"), None)
        if not self.main or self.pk.xml(self.main) is None or self.pk.xml(self.main).tag != f"{W}document":
            raise ValueError("this isn't a Word file")
        colours, fonts = theme_of(self.pk.xml((self.pk.related(self.main, "theme") or [""])[0]))
        self.scheme = Scheme(colours, fonts)
        self.facts.theme, self.facts.theme_fonts = colours, fonts
        root = self.pk.xml((self.pk.related(self.main, "styles") or [""])[0])
        self.styles, self.defaults, self.normal = {}, None, None
        if root is not None:
            self.defaults = root.find(f"{W}docDefaults/{W}rPrDefault/{W}rPr")
            for s in root.findall(f"{W}style"):
                self.styles[s.get(f"{W}styleId")] = s
                if s.get(f"{W}type") == "paragraph" and s.get(f"{W}default") == "1":
                    self.normal = s.get(f"{W}styleId")

    def chain(self, sid):
        out = []
        while sid in self.styles and sid not in [o.get(f"{W}styleId") for o in out]:
            out.append(self.styles[sid])
            based = self.styles[sid].find(f"{W}basedOn")
            sid = based.get(f"{W}val") if based is not None else None
        return out

    def theme_colour(self, node, attr="themeColor", tint="themeTint", shade="themeShade"):
        slot = node.get(W + attr)
        if not slot or slot == "none":
            return None
        slot = WORD_SLOTS.get(slot, slot)
        base = self.scheme.colours.get(slot)
        if not base:
            return None
        mods = []
        if node.get(W + tint):
            v = int(node.get(W + tint), 16) / 255
            mods = [("lumMod", v), ("lumOff", 1 - v)]
        elif node.get(W + shade):
            mods = [("lumMod", int(node.get(W + shade), 16) / 255)]
        return {"hex": "#" + modify(base, mods), "base": "#" + base, "via": slot}

    def colour(self, node):
        if node is None:
            return None
        t = self.theme_colour(node)
        v = node.get(f"{W}val", "")
        return t or ({"hex": "#" + v.upper(), "base": "#" + v.upper(), "via": ""} if re.fullmatch("[0-9A-Fa-f]{6}", v) else None)

    def shade(self, holder):
        s = holder.find(f"{W}shd") if holder is not None else None
        if s is None:
            return None
        t = self.theme_colour(s, "themeFill", "themeFillTint", "themeFillShade")
        v = s.get(f"{W}fill", "")
        return t or ({"hex": "#" + v.upper(), "base": "#" + v.upper(), "via": ""} if re.fullmatch("[0-9A-Fa-f]{6}", v) else None)

    def read(self):
        root = self.pk.xml(self.main)
        self.page = "#FFFFFF"
        bg = root.find(f"{W}background")
        if bg is not None and re.fullmatch("[0-9A-Fa-f]{6}", bg.get(f"{W}color", "")):
            self.page = "#" + bg.get(f"{W}color").upper()
        parts = [(self.main, "")] + [(t, label) for kind, label in (("header", "Header"), ("footer", "Footer"), ("footnotes", "Footnotes"))
                                     for t in dict.fromkeys(self.pk.related(self.main, kind))]
        for part, label in parts:
            tree = self.pk.xml(part)
            if tree is None:
                continue
            self.part, self.rels, self.label, self.heading = part, self.pk.rels(part), label, ""
            self.walk(tree.find(f"{W}body") if part == self.main else tree, self.page)
        self.facts.count = f"{len(self.facts.texts)} paragraphs"
        return self.facts

    def place(self):
        return self.label or (f"Under '{self.heading}'" if self.heading else "Before the first heading")

    def walk(self, node, bg):
        for el in node if node is not None else []:
            if el.tag == f"{W}p":
                self.paragraph(el, bg)
            elif el.tag == f"{W}tbl":
                styled = el.find(f"{W}tblPr/{W}tblStyle")
                plain = styled is None or styled.get(f"{W}val") in ("TableGrid", "TableNormal")
                for cell in el.iter(f"{W}tc"):
                    s = self.shade(cell.find(f"{W}tcPr"))
                    if s:
                        self.facts.colour(s["hex"], "table cell", self.place(), via=s["via"], base=s["base"])
                    self.walk([x for x in cell if x.tag != f"{W}tbl"], s["hex"] if s else bg if plain else None)
            elif el.tag in (f"{W}sdt", f"{W}sdtContent", f"{W}ins", f"{W}footnote"):
                self.walk(el, bg)

    def paragraph(self, p, bg):
        ppr = p.find(f"{W}pPr")
        ps = ppr.find(f"{W}pStyle") if ppr is not None else None
        chain = self.chain(ps.get(f"{W}val") if ps is not None else self.normal)
        whole = "".join(t.text or "" for t in p.iter(f"{W}t"))
        name = (chain[0].find(f"{W}name").get(f"{W}val", "") if chain and chain[0].find(f"{W}name") is not None else "").lower()
        if (name.startswith("heading") or name == "title") and whole.strip():
            self.heading = short(whole, 40)
        if whole.strip():
            self.facts.texts.append((whole, self.place()))
        shade = self.shade(ppr) or next((s for st in chain for s in [self.shade(st.find(f"{W}pPr"))] if s), None)
        if shade and whole.strip():
            self.facts.colour(shade["hex"], "shading", self.place(), via=shade["via"], base=shade["base"])
            bg = shade["hex"]
        for run in p.iter(f"{W}r"):
            for d in run.iter(f"{W}drawing"):
                self.drawing(d, bg)
            said = "".join(t.text or "" for t in run.findall(f"{W}t"))
            if said.strip():
                self.run(run, said, chain, bg)

    def run(self, run, said, chain, bg):
        rpr = run.find(f"{W}rPr")
        rs = rpr.find(f"{W}rStyle") if rpr is not None else None
        props = [rpr] + [s.find(f"{W}rPr") for s in (self.chain(rs.get(f"{W}val")) if rs is not None else []) + chain] + [self.defaults]
        props = [x for x in props if x is not None]
        style = f"style '{chain[0].find(W + 'name').get(W + 'val')}'" if chain and chain[0].find(f"{W}name") is not None else ""
        get = lambda tag: next(((x.find(W + tag), i) for i, x in enumerate(props) if x.find(W + tag) is not None), (None, 0))
        node, at = get("color")
        c = self.colour(node) or {"hex": "#000000", "base": "#000000", "via": ""}
        shade = self.shade(rpr)
        high = get("highlight")[0]
        if high is not None and HIGHLIGHT.get(high.get(f"{W}val")):
            shade = {"hex": "#" + HIGHLIGHT[high.get(f"{W}val")], "via": ""}
            self.facts.colour(shade["hex"], "highlight", self.place(), short(said), soft=True)
        bg = shade["hex"] if shade else bg
        self.facts.colour(c["hex"], "text", self.place(), short(said), c["via"] or (style if at else ""), c["base"], bg=bg)
        family, slot, at = None, "", 0
        for at, x in enumerate(props):
            f = x.find(f"{W}rFonts")
            if f is None:
                continue
            t = f.get(f"{W}asciiTheme")
            family, slot = (self.scheme.fonts.get("mj" if t.startswith("major") else "mn"), "mj" if t.startswith("major") else "mn") if t else (f.get(f"{W}ascii") or f.get(f"{W}hAnsi"), "")
            if family:
                break
        if family:
            self.facts.font(family, self.place(), short(said), slot or (style if at else ""))
        size = get("sz")[0]
        self.facts.pair(c["hex"], bg, (int(size.get(f"{W}val")) if size is not None else 20) / 2 * 4 / 3, on(get("b")[0]) if get("b")[0] is not None else False, self.place(), short(said))

    def drawing(self, d, bg):
        for pic in d.iter(f"{PIC}pic"):
            blip = pic.find(f".//{A}blip")
            xf, ext = pic.find(f"{PIC}spPr/{A}xfrm"), pic.find(f"{PIC}spPr/{A}xfrm/{A}ext")
            if blip is None or ext is None:
                continue
            svg = blip.find(f".//{SVG}svgBlip")
            _, target = self.rels.get((svg.get(f"{R}embed") if svg is not None else None) or blip.get(f"{R}embed"), (None, None))
            crop, n = pic.find(f".//{A}srcRect"), d.find(f".//{WP}docPr")
            if target in self.pk.names:
                self.facts.images.append({"data": self.pk.data(target), "name": f"{n.get('name', '')} {n.get('descr', '')}" if n is not None else "", "file": target,
                                          "w": int(ext.get("cx")) / EMU, "h": int(ext.get("cy")) / EMU, "rotation": int(xf.get("rot", 0)) / 60000 % 360,
                                          "flipped": xf.get("flipH") == "1" or xf.get("flipV") == "1",
                                          "cropped": crop is not None and any(abs(int(crop.get(k, 0))) > 1500 for k in "ltrb"), "bg": bg, "where": self.place(),
                                          "ref": {"part": self.part, "id": n.get("id") if n is not None else None, "sx": 1, "sy": 1}})
        for shape in d.iter():   # drawn shapes: their fills and lines
            if shape.tag.endswith("}spPr") and not shape.tag.startswith(PIC):
                for what, holder in (("fill", shape), ("line", shape.find(f"{A}ln"))):
                    f = fill_of(holder, self.scheme)
                    if f and f[1]:
                        self.facts.colour(f[1]["hex"], what, self.place(), via=f[1]["via"], base=f[1]["base"])
        for ref in d.iter(f"{C}chart"):
            _, target = self.rels.get(ref.get(f"{R}id"), (None, None))
            root = self.pk.xml(target) if target else None
            foreign = bool(target and self.pk.related(target, "themeOverride"))
            for c, own in chart_colours(root, self.scheme) if root is not None else []:
                self.facts.colour(c["hex"], "chart", self.place(), via=c["via"], base=c["base"], soft=not own or foreign)


def read_docx(path):
    return Document(path).read()
