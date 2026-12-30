#!/usr/bin/env python3
"""Templates: pieces that should look the same every time, with parts that stay and parts that change.

  list    [--brand PACK]                                    the brand's templates, with what each one needs
  fill    <id> values.json -o out.html [--brand PACK]       fill one in, check the limits, and prove that the rest stayed the same
  verify  <id> <file> [--brand PACK]                        was anything changed that should have stayed?
  parts   <file>                                            which parts of a file are marked (before you add it)
  add     <pack> <file> --id ID --name NAME --use-for TEXT --slots slots.json [--preview PNG] [--generated]
  remove  <pack> <id>

How parts are marked in the file:
  web page     data-slot="headline" on the element whose text changes, or on an <img> whose picture changes; data-exact="legal" on text that must stay word for word
               data-lines="2" is the most lines a text may take
  PowerPoint   the shape's name in the Selection Pane: slot:headline, exact:legal. A picture that changes is a picture named slot:photo
Everything that isn't a slot stays. slots.json is a list: [{"id": "headline", "label": "Headline", "max": 45, "example": "..."}, {"id": "photo", "kind": "image", "optional": true}].
values.json gives a text (or an image path) per slot. A line break in a text is kept. PowerPoint templates need python-pptx to be filled in.
"""
import argparse
import base64
import datetime as dt
import html
import json
import mimetypes
import os
import re
import sys
import zipfile
from html.parser import HTMLParser

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import BrandError, load_pack, read_json, write_json  # noqa: E402
from read_web import data_of, local  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Stop(Exception):
    pass


# ---------------------------------------------------------------- web pages

class Marks(HTMLParser):
    """Where the marked parts of a page are: {kind, id, tag, start, open_end, close_start}."""

    def __init__(self, source):
        super().__init__(convert_charrefs=False)
        self.source, self.lines = source, [0]
        for line in source.split("\n"):
            self.lines.append(self.lines[-1] + len(line) + 1)
        self.found, self.stack = [], []
        self.feed(source)
        self.close()
        if any(m["close_start"] is None for m in self.found):
            raise Stop("a marked element is never closed: " + ", ".join(m["id"] for m in self.found if m["close_start"] is None))

    def here(self):
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs, closed=False):
        start, d = self.here(), dict(attrs)
        end = start + len(self.get_starttag_text())
        kind = "slot" if d.get("data-slot") else "exact" if d.get("data-exact") else None
        mark = {"kind": kind, "id": d.get("data-slot") or d.get("data-exact"), "tag": tag, "start": start, "open_end": end, "close_start": None} if kind else None
        if mark:
            self.found.append(mark)
        if tag in VOID or closed:
            if mark:
                mark["close_start"] = end
        else:
            self.stack.append((tag, mark))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs, closed=True)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                for _, mark in self.stack[i:]:
                    if mark and mark["close_start"] is None:
                        mark["close_start"] = self.here()
                del self.stack[i:]
                return


def plain(fragment):
    text = re.sub(r"<br\s*/?>", "\n", fragment, flags=re.I)
    return "\n".join(" ".join(x.split()) for x in html.unescape(re.sub(r"<[^>]*>", "", text)).split("\n")).strip()


def html_parts(source):
    out = []
    for m in Marks(source).found:
        image = m["tag"] == "img"
        out.append({"kind": m["kind"], "id": m["id"], "image": image, "text": "" if image else plain(source[m["open_end"]:m["close_start"]])})
    return out


def embed(source, folder):
    """Put the files a page uses inside the page, so the finished piece is one file that works anywhere."""
    def uri(ref, base):
        if ref.startswith("data:"):
            return ref
        data = data_of(ref, base)
        if data is None:
            return None
        kind = mimetypes.guess_type(ref.split("?")[0])[0] or "application/octet-stream"
        return f"data:{kind};base64,{base64.b64encode(data).decode()}"

    def css(text, base):
        return re.sub(r"""url\(\s*(["']?)([^"')]+)\1\s*\)""", lambda m: f'url("{uri(m.group(2), base) or m.group(2)}")' if not m.group(2).startswith(("data:", "#")) else m.group(0), text)

    def link(m):
        href = re.search(r"""href\s*=\s*["']([^"']+)""", m.group(0), re.I)
        path = local(href.group(1), folder) if href and re.search(r"rel\s*=\s*[\"']?stylesheet", m.group(0), re.I) else None
        if not path:
            return m.group(0)
        with open(path, encoding="utf-8") as fh:
            return "<style>" + css(fh.read(), os.path.dirname(path)) + "</style>"

    def script(m):
        path = local(m.group(1), folder)
        if not path:
            return m.group(0)
        with open(path, encoding="utf-8") as fh:
            return "<script>" + fh.read().replace("</script", "<\\/script") + "</script>"

    source = re.sub(r"(<style\b[^>]*>)(.*?)(</style>)", lambda m: m.group(1) + css(m.group(2), folder) + m.group(3), source, flags=re.S | re.I)
    source = re.sub(r"<link\b[^>]*>", link, source, flags=re.I)
    source = re.sub(r"""<script\b[^>]*?src\s*=\s*["']([^"']+)["'][^>]*>\s*</script>""", script, source, flags=re.I)
    return re.sub(r"""(<img\b[^>]*?\ssrc\s*=\s*)(["'])([^"']+)\2""", lambda m: f'{m.group(1)}"{uri(m.group(3), folder) or m.group(3)}"', source, flags=re.I)


def fill_html(template, values, out):
    with open(template, encoding="utf-8") as fh:
        source = embed(fh.read(), os.path.dirname(os.path.abspath(template)))
    edits = []
    for m in Marks(source).found:
        if m["kind"] != "slot" or m["id"] not in values:
            continue
        v = values[m["id"]]
        if m["tag"] == "img":
            tag = source[m["start"]:m["open_end"]]
            with open(v, "rb") as fh:
                new = f"data:{mimetypes.guess_type(v)[0] or 'image/png'};base64,{base64.b64encode(fh.read()).decode()}"
            edits.append((m["start"], m["open_end"], re.sub(r"""(\ssrc\s*=\s*)(["']).*?\2""", lambda x: f'{x.group(1)}"{new}"', tag, count=1, flags=re.S)))
        else:
            edits.append((m["open_end"], m["close_start"], "<br>".join(html.escape(x, quote=False) for x in v.split("\n"))))
    for a, b, new in sorted(edits, reverse=True):
        source = source[:a] + new + source[b:]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(source)


def html_skeleton(path, embedded):
    """The page with every slot emptied: what must be the same in every piece."""
    with open(path, encoding="utf-8") as fh:
        source = fh.read()
    source = embed(source, os.path.dirname(os.path.abspath(path))) if embedded else source
    pieces, at = [], 0
    for m in sorted(Marks(source).found, key=lambda m: m["start"]):
        if m["kind"] != "slot" or m["start"] < at:
            continue
        opening = source[m["start"]:m["open_end"]]
        if m["tag"] == "img":
            opening = re.sub(r"""(\s(?:src|alt)\s*=\s*)(["']).*?\2""", r"\1''", opening, flags=re.S)
        pieces.append(source[at:m["start"]] + opening + f"[{m['id']}]")
        at = m["close_start"]
    return "".join(pieces) + source[at:]


FITS = r"""(async () => {
  await document.fonts.ready;
  const width = (f) => { const c = document.createElement("canvas").getContext("2d"); c.font = "80px " + f; return c.measureText("mmmWWWiiigg").width; };
  const has = (f) => [...document.fonts].some(x => x.family.replace(/["']/g, "") === f && x.status === "loaded")
    || ["serif", "monospace"].every(g => width(`"${f}", ${g}`) !== width(g));
  const out = { fonts: [], tight: [] }, W = innerWidth, H = innerHeight, seen = [];
  for (const e of document.querySelectorAll("[data-slot], [data-exact]")) {
    if (e.tagName === "IMG" || !e.textContent.trim()) continue;
    const s = getComputedStyle(e), f = s.fontFamily.split(",")[0].replace(/["']/g, "").trim(), r = document.createRange();
    r.selectNodeContents(e);
    const b = r.getBoundingClientRect(), lines = Math.round(b.height / (parseFloat(s.lineHeight) || parseFloat(s.fontSize) * 1.2)), most = +(e.dataset.lines || 0);
    if (!has(f) && !out.fonts.includes(f)) out.fonts.push(f);
    if (b.left < -1 || b.top < -1 || b.right > W + 1 || b.bottom > H + 1 || e.scrollWidth > e.clientWidth + 2 && s.display !== "inline" || most && lines > most)
      out.tight.push(e.dataset.slot || e.dataset.exact);
    for (const q of r.getClientRects()) seen.push({ e, l: q.left, r: q.right, t: q.top + q.height * .2, b: q.bottom - q.height * .2 });   // letters rarely fill the line
  }
  for (const a of seen) for (const b of seen)
    if (a.e !== b.e && !a.e.contains(b.e) && !b.e.contains(a.e) && a.l < b.r - 2 && b.l < a.r - 2 && a.t < b.b && b.t < a.b) {
      const id = (b.e.dataset.slot || b.e.dataset.exact);
      if (!out.tight.includes(id)) out.tight.push(id);
    }
  return out;
})()"""


# ---------------------------------------------------------------- PowerPoint

NAME = re.compile(r"^(slot|exact):([\w-]+)$")


def pptx():
    try:
        import pptx as lib
        return lib
    except ImportError:
        raise Stop("filling in a PowerPoint template needs python-pptx (pip install python-pptx)")


def shapes_of(prs):
    def walk(shapes):
        for s in shapes:
            yield s
            if s.shape_type == 6:
                yield from walk(s.shapes)
    for i, slide in enumerate(prs.slides, 1):
        for s in walk(slide.shapes):
            yield i, slide, s


def pptx_parts(path):
    out = []
    for i, _, s in shapes_of(pptx().Presentation(path)):
        m = NAME.match(s.name)
        if m:
            image = s.shape_type == 13
            if not image and not s.has_text_frame:
                raise Stop(f"'{s.name}' on slide {i} holds no text or picture")
            out.append({"kind": m.group(1), "id": m.group(2), "image": image, "text": "" if image else s.text_frame.text.replace("\v", "\n").strip(), "slide": i})
    return out


def set_text(frame, text):
    """New text in the look of the first run. Every line becomes a paragraph like the first one."""
    import copy
    first = frame.paragraphs[0]._p
    ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for p in frame.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    runs = first.findall(ns + "r")
    if not runs:
        frame.paragraphs[0].add_run()
        runs = first.findall(ns + "r")
    for el in list(first):
        if el.tag in (ns + "r", ns + "br", ns + "fld") and el is not runs[0]:
            first.remove(el)
    lines, last = text.split("\n"), first
    model = copy.deepcopy(first)
    runs[0].find(ns + "t").text = lines[0]
    for line in lines[1:]:
        p = copy.deepcopy(model)
        p.find(ns + "r").find(ns + "t").text = line
        last.addnext(p)
        last = p


def fill_pptx(template, values, out):
    prs = pptx().Presentation(template)
    for _, slide, s in shapes_of(prs):
        m = NAME.match(s.name)
        if not m or m.group(1) != "slot" or m.group(2) not in values:
            continue
        v = values[m.group(2)]
        if s.shape_type == 13:   # keep the frame, and crop the new picture to fit it
            part, rid = slide.part.get_or_add_image_part(v)
            s._element.blipFill.blip.rEmbed = rid
            (w, h), box = part.image.size, s.width / s.height
            s.crop_left = s.crop_right = max(0, (1 - box / (w / h)) / 2)
            s.crop_top = s.crop_bottom = max(0, (1 - (w / h) / box) / 2)
        else:
            set_text(s.text_frame, v)
    prs.save(out)


def pptx_skeleton(path):
    """Every slide, layout, master and theme with the slots emptied, and the pictures that aren't slots."""
    import hashlib
    from read_office import A, P, Package, R
    import xml.etree.ElementTree as ET
    pk, out = Package(path), {}
    order = [pk.rels("ppt/presentation.xml")[s.get(f"{R}id")][1] for s in pk.xml("ppt/presentation.xml").iter(f"{P}sldId")]
    parts = order + sorted(n for n in pk.names if re.match(r"ppt/(slideLayouts|slideMasters|theme)/[^/]+\.xml$", n))
    for part in parts:
        root, rels = pk.xml(part), pk.rels(part)
        for el in root.iter():
            n = el.find(f"{P}nvSpPr/{P}cNvPr") if el.tag == f"{P}sp" else el.find(f"{P}nvPicPr/{P}cNvPr") if el.tag == f"{P}pic" else None
            m = NAME.match(n.get("name", "")) if n is not None else None
            if m and m.group(1) == "slot":
                n.attrib.pop("descr", None)
                body, fill = el.find(f"{P}txBody"), el.find(f"{P}blipFill")
                for holder in (body, fill):
                    for child in list(holder) if holder is not None else []:
                        if child.tag in (f"{A}p", f"{A}blip", f"{A}srcRect"):
                            holder.remove(child)
        for el in root.iter():
            for k, v in list(el.attrib.items()):
                if k.startswith(R):
                    target = rels.get(v, ("", None))[1]
                    el.set(k, hashlib.sha1(pk.data(target)).hexdigest()[:12] if target in pk.names and "/media/" in target else "file")
        label = f"slide {order.index(part) + 1}" if part in order else os.path.basename(part)
        for el in root.iter():   # whitespace between elements isn't content
            if el.text and not el.text.strip() and el.tag != f"{A}t":
                el.text = None
            el.tail = None
        out[label] = ET.tostring(root, encoding="unicode")
    return out


# ---------------------------------------------------------------- shared

def kind_of(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in (".html", ".htm"):
        return "html"
    if ext == ".pptx":
        return "pptx"
    raise Stop(f"templates can be web pages (.html) or PowerPoint files (.pptx), not {ext or 'this file'}")


def parts_of(path):
    if kind_of(path) == "pptx":
        return pptx_parts(path)
    with open(path, encoding="utf-8") as fh:
        return html_parts(fh.read())


def template(pack, tid):
    items = pack.m("templates.items", []) or []
    t = next((t for t in items if t["id"] == tid), None)
    if not t:
        raise Stop(f"no template '{tid}'. The brand has: " + (", ".join(t["id"] for t in items) or "none"))
    return t


def problems(t, values, folder="."):
    """What is wrong with these values: missing, unknown, too long, or a picture that isn't there."""
    out, slots = [], {s["id"]: s for s in t["slots"]}
    for k in values:
        if k not in slots:
            fixed = any(e["id"] == k for e in t.get("exact", []))
            out.append(f"'{k}' " + ("must stay word for word, so it can't be filled in" if fixed else "isn't a part of this template"))
    for sid, s in slots.items():
        v = values.get(sid)
        if v is None or v == "":
            if not s.get("optional"):
                out.append(f"'{sid}' ({s['label']}) is missing")
        elif not isinstance(v, str):
            out.append(f"'{sid}' must be text")
        elif s.get("kind") == "image":
            if not os.path.isfile(os.path.join(folder, v)):
                out.append(f"'{sid}': no picture at {v}")
        elif s.get("max") and len(v.replace("\n", " ")) > s["max"]:
            out.append(f"'{sid}' has {len(v)} characters and the limit is {s['max']}: \"{v}\"")
    return out


def differences(pack, t, path):
    """What changed in a finished piece that should have stayed the same."""
    source, out = pack.path(t["file"]), []
    if kind_of(path) != kind_of(source):
        raise Stop(f"this template makes {kind_of(source)} files")
    have = {}
    for p in parts_of(path):
        have.setdefault(p["id"], []).append(p)
    for e in t.get("exact", []):
        got = have.get(e["id"])
        if not got:
            out.append(f"the fixed text '{e['id']}' is gone")
        elif any(" ".join(g["text"].split()) != " ".join(e["text"].split()) for g in got):
            out.append(f"the fixed text '{e['id']}' was changed to \"{got[0]['text']}\"")
    for s in t["slots"]:
        if s["id"] not in have:
            out.append(f"the part '{s['id']}' is gone")
        elif s.get("max") and s.get("kind") != "image":
            n = max(len(p["text"].replace("\n", " ")) for p in have[s["id"]])
            if n > s["max"]:
                out.append(f"'{s['id']}' has {n} characters and the limit is {s['max']}")
    if kind_of(path) == "html":
        same = html_skeleton(source, True) == html_skeleton(path, False)
        if not same and not out:
            out.append("something outside the changeable parts is different (layout, styles or logo)")
    else:
        a, b = pptx_skeleton(source), pptx_skeleton(path)
        changed = [k for k in dict.fromkeys(list(a) + list(b)) if a.get(k) != b.get(k)]
        if changed and not out:
            out.append("something outside the changeable parts is different on " + ", ".join(changed))
    return out


def cmd_list(a):
    items = load_pack(a.brand).m("templates.items", []) or []
    if not items:
        print("This brand has no templates.")
    for t in items:
        print(f"{t['id']}: {t['name']} ({t['type']}). For: {t['useFor']}" + (" (proposal)" if t.get("generated") else ""))
        for s in t["slots"]:
            print(f"  {s['id']}: {s['label']}" + (", picture" if s.get("kind") == "image" else f", up to {s['max']} characters" if s.get("max") else "") + (", optional" if s.get("optional") else ""))
        for e in t.get("exact", []):
            print(f"  always: \"{e['text']}\"")


def cmd_fill(a):
    pack = load_pack(a.brand)
    t = template(pack, a.id)
    values = read_json(a.values)
    if not isinstance(values, dict):
        raise Stop("values.json must hold one object: {\"headline\": \"...\"}")
    folder = os.path.dirname(os.path.abspath(a.values))
    bad = problems(t, values, folder)
    if bad:
        raise Stop("not filled in:\n  " + "\n  ".join(bad))
    if kind_of(a.out) != kind_of(t["file"]):
        raise Stop(f"this template makes a {os.path.splitext(t['file'])[1]} file")
    if os.path.exists(a.out):
        raise Stop(f"{a.out} exists already. Give the new one its own name, such as -v2")
    images = {s["id"] for s in t["slots"] if s.get("kind") == "image"}
    # An optional text that isn't given is emptied, so the template's example never slips into a finished piece.
    full = {s["id"]: "" for s in t["slots"] if s.get("optional") and s["id"] not in images}
    full.update({k: os.path.join(folder, v) if k in images else v for k, v in values.items() if v or k not in images})
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    (fill_html if kind_of(t["file"]) == "html" else fill_pptx)(pack.path(t["file"]), full, a.out)
    wrong = differences(pack, t, a.out)
    if wrong:
        os.unlink(a.out)
        raise Stop("the result didn't match the template, so it wasn't kept:\n  " + "\n  ".join(wrong))
    print(f"{a.out}: made from '{t['id']}'. Everything that should stay is unchanged.")
    if kind_of(t["file"]) == "html" and t.get("size"):
        look(t, a)
    elif a.png:
        raise Stop("--png works for web page templates with a size")


def look(t, a):
    """Open the finished page: does every text fit, did the fonts load? Then save the picture."""
    import browser
    w, h = map(int, t["size"].split("x"))
    try:
        with browser.Page(a.out, w, h, scale=a.scale) as page:
            seen = page.evaluate(FITS)
            if seen["tight"]:
                print("Doesn't fit: " + ", ".join(seen["tight"]) + ". The words are too wide, run over too many lines, or touch another text. Write it shorter and fill it in again.")
            if seen["fonts"]:
                print("Font not loaded here: " + ", ".join(seen["fonts"]) + ". The picture would show another font. Put the font file next to the template, or install it.")
            if a.png:
                page.screenshot(a.png)
                print(f"{a.png}: picture, {w * a.scale} x {h * a.scale} px. Look at it before you hand it over.")
    except OSError as e:
        print(f"Not opened in a browser here ({e}). Take a screenshot of the page at {w} x {h} and check that every text fits.")


def cmd_verify(a):
    pack = load_pack(a.brand)
    wrong = differences(pack, template(pack, a.id), a.file)
    if wrong:
        print("changed, but should have stayed:\n  " + "\n  ".join(wrong))
        sys.exit(1)
    print("Everything that should stay is unchanged.")


def cmd_parts(a):
    found = parts_of(a.file)
    if not found:
        print("no marked parts")
    for p in found:
        print(f"{p['kind']}:{p['id']}" + (f" (slide {p['slide']})" if p.get("slide") else "") + (": picture" if p["image"] else f": {json.dumps(p['text'], ensure_ascii=False)} ({len(p['text'])} characters)"))


def cmd_add(a):
    try:
        from showcase import image_size, keep, save
    except ImportError:   # inside a packaged brand
        raise Stop("templates are added to the brand's source pack, with the brand-system skill")
    found = parts_of(a.file)
    marked = {p["id"]: p for p in found if p["kind"] == "slot"}
    slots = read_json(a.slots)
    bad = [f"slot '{s.get('id')}' isn't marked in the file" for s in slots if s.get("id") not in marked]
    bad += [f"'{i}' is marked in the file but isn't in {os.path.basename(a.slots)}" for i in marked if i not in [s.get("id") for s in slots]]
    for s in slots:
        p = marked.get(s.get("id"))
        if not p:
            continue
        s.setdefault("label", s["id"].replace("-", " ").capitalize())
        if p["image"]:
            s["kind"] = "image"
        else:
            s.setdefault("example", p["text"])
            if s.get("max") and len(p["text"]) > s["max"]:
                bad.append(f"the text in '{s['id']}' is already longer than its limit of {s['max']}")
    if bad:
        raise Stop("not added:\n  " + "\n  ".join(bad))
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.id):
        raise Stop("the id can only hold small letters, digits and hyphens")
    exact = list({p["id"]: {"id": p["id"], "text": p["text"]} for p in found if p["kind"] == "exact"}.values())
    entry = {"id": a.id, "name": a.name, "type": a.type or ("PowerPoint slide" if kind_of(a.file) == "pptx" else "social post"), "useFor": a.use_for,
             "file": keep(a.pack, a.file, "templates", a.id), "slots": slots}
    if exact:
        entry["exact"] = exact
    if a.keep:
        entry["keep"] = a.keep
    if a.preview:
        w, h = image_size(a.preview)
        entry["preview"] = keep(a.pack, a.preview, "templates", a.id)
        if kind_of(a.file) == "html":
            entry["size"] = f"{w}x{h}"
    if a.size:
        entry["size"] = a.size
    if a.generated:
        entry["generated"] = f"made with Claude on {dt.date.today().isoformat()}"
    save(a.pack, "templates", entry)
    from check_file import Brand, check, show
    report, _ = check(a.file, Brand(load_pack(a.pack)))
    if report["must"]:
        print("\nThe file check found something in this template. Every piece made from it repeats that, so fix it first:\n\n" + show(report))


def cmd_remove(a):
    path = os.path.join(a.pack, "brand.json")
    m = read_json(path)
    items = (m.get("templates") or {}).get("items", [])
    gone = next((t for t in items if t["id"] == a.id), None)
    if not gone:
        raise Stop(f"no template '{a.id}'")
    m["templates"]["items"] = [t for t in items if t is not gone]
    write_json(path, m)
    print(f"removed '{a.id}' from the brand. Its files are still in assets/templates/")


def main():
    ap = argparse.ArgumentParser(description="Brand templates", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("list"); p.add_argument("--brand", default=HERE); p.set_defaults(fn=cmd_list)
    p = sp.add_parser("fill"); p.add_argument("id"); p.add_argument("values"); p.add_argument("-o", "--out", required=True); p.add_argument("--png")
    p.add_argument("--scale", type=int, default=1, choices=[1, 2]); p.add_argument("--brand", default=HERE); p.set_defaults(fn=cmd_fill)
    p = sp.add_parser("verify"); p.add_argument("id"); p.add_argument("file"); p.add_argument("--brand", default=HERE); p.set_defaults(fn=cmd_verify)
    p = sp.add_parser("parts"); p.add_argument("file"); p.set_defaults(fn=cmd_parts)
    p = sp.add_parser("add"); p.add_argument("pack"); p.add_argument("file"); p.add_argument("--id", required=True); p.add_argument("--name", required=True)
    p.add_argument("--use-for", required=True); p.add_argument("--slots", required=True); p.add_argument("--type"); p.add_argument("--keep", help="in words: what always stays")
    p.add_argument("--preview"); p.add_argument("--size"); p.add_argument("--generated", action="store_true"); p.set_defaults(fn=cmd_add)
    p = sp.add_parser("remove"); p.add_argument("pack"); p.add_argument("id"); p.set_defaults(fn=cmd_remove)
    a = ap.parse_args()
    try:
        a.fn(a)
    except (Stop, BrandError, FileNotFoundError, json.JSONDecodeError, zipfile.BadZipFile) as e:
        print(e, file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
