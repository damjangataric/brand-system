#!/usr/bin/env python3
"""Build the PowerPoint files of the fictional example brand (needs python-pptx, and Pillow to draw the logo).

  vertigoat/assets/templates/one-number.pptx   the slide template in the Vertigoat pack
  off-brand-deck.pptx                          a deck with mistakes on purpose, to try the file check on

Usage: python examples/build_files.py
"""
import os
import re
import sys

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.dml import MSO_THEME_COLOR as T
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
PACK = os.path.join(HERE, "vertigoat")
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "brand-system", "scripts"))
from brandlib import render_svg  # noqa: E402

COLOURS = {"dk1": "14213D", "lt1": "F7FAFC", "dk2": "2F6096", "lt2": "E4EEF5", "accent1": "14213D", "accent2": "FF6B1A", "accent3": "2F6096",
           "accent4": "8AA4BC", "accent5": "B84300", "accent6": "CFE3EF", "hlink": "2F6096", "folHlink": "2F4B70"}


def logo(name, px=900):
    out = os.path.join(os.environ.get("TMPDIR", "/tmp"), f"vertigoat-{name}.png")
    with open(os.path.join(PACK, "assets", "logo", name + ".svg"), encoding="utf-8") as fh:
        render_svg(fh.read(), out, px)
    return out


def deck(colours=None, font=None):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    prs.core_properties.author = prs.core_properties.last_modified_by = "Vertigoat"
    if colours:
        part = next(r.target_part for r in prs.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
        xml = part.blob.decode("utf-8")
        for slot, value in colours.items():
            xml = re.sub(rf"(<a:{slot}>).*?(</a:{slot}>)", rf'\g<1><a:srgbClr val="{value}"/>\g<2>', xml, flags=re.S)
        xml = re.sub(r'(<a:(?:major|minor)Font>\s*<a:latin typeface=")[^"]*', rf"\g<1>{font}", xml)
        part._blob = xml.encode("utf-8")
    return prs


def text(shapes, name, words, box, size, colour, bold=False, font=None, anchor=MSO_ANCHOR.TOP):
    s = shapes.add_textbox(*(Inches(v) for v in box))
    s.name = name
    f = s.text_frame
    f.word_wrap, f.vertical_anchor = True, anchor
    f.margin_left = f.margin_right = f.margin_top = f.margin_bottom = 0
    r = f.paragraphs[0].add_run()
    r.text, r.font.size, r.font.bold = words, Pt(size), bold
    if font:
        r.font.name = font
    if isinstance(colour, str):
        r.font.color.rgb = RGBColor.from_string(colour)
    else:
        r.font.color.theme_color = colour
    return s


def one_number():
    prs = deck(COLOURS, "Arial")
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.shapes.add_picture(os.path.join(PACK, "assets", "backgrounds", "hairpins-light-1920x1080.png"), 0, 0, prs.slide_width, prs.slide_height).name = "Background"
    s.shapes.add_picture(render_horn(), Inches(.79), Inches(.72), height=Inches(.31)).name = "Horn"
    text(s.shapes, "slot:topic", "Deliveries, January", (1.27, .74, 7, .35), 18, T.TEXT_2, bold=True)
    text(s.shapes, "slot:number", "96%", (.75, 1.65, 7.6, 1.9), 138, T.TEXT_1, bold=True, anchor=MSO_ANCHOR.MIDDLE)
    text(s.shapes, "slot:meaning", "of parcels above 1,500 metres arrived on the day we said.", (.79, 3.85, 7.4, 1.3), 30, T.TEXT_1)
    text(s.shapes, "slot:source", "Vertigoat route data, 1 to 31 January", (.79, 5.3, 7.4, .35), 16, T.TEXT_2)
    s.shapes.add_picture(logo("horizontal-full"), Inches(.79), Inches(6.35), width=Inches(2.05)).name = "Logo"
    text(s.shapes, "exact:how-we-count", "On the day means before midnight, snow included.", (3.4, 6.58, 5, .3), 14, T.TEXT_2)
    prs.save(os.path.join(PACK, "assets", "templates", "one-number.pptx"))


def render_horn():
    out = os.path.join(os.environ.get("TMPDIR", "/tmp"), "vertigoat-horn.png")
    with open(os.path.join(PACK, "assets", "elements", "horn.svg"), encoding="utf-8") as fh:
        render_svg(fh.read(), out, 300)
    return out


def off_brand():
    """What a rushed deck looks like. Each mistake is noted, and the tests look for every one of them."""
    prs = deck()                                                                                 # the file's own theme: Office colours, Calibri
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = RGBColor.from_string("14213D")
    text(s.shapes, "Title", "A seamless winter", (.8, 2.4, 9, 1.2), 60, "F7FAFC", True, "Arial")        # a word to avoid
    text(s.shapes, "Subtitle", "Quarterly review for partners", (.8, 3.8, 9, .6), 24, "2F6096", font="Arial")   # hard to read on the dark blue
    s.shapes.add_picture(logo("horizontal-full"), Inches(.8), Inches(6.2), width=Inches(2.4)).name = "Logo"      # the version for light backgrounds

    s = prs.slides.add_slide(prs.slide_layouts[6])
    text(s.shapes, "Title", "Where the parcels went", (.8, .6, 9, .8), 36, "14213D", True, "Arial")
    data = CategoryChartData()
    data.categories = ["November", "December", "January"]
    data.add_series("Valley", (41, 62, 48))
    data.add_series("Above 1,500 m", (18, 33, 37))
    s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(.8), Inches(1.7), Inches(7.5), Inches(4.6), data)    # Office blue and red
    text(s.shapes, "Note", "January was the first month with the new routes. Thirty-seven parcels in a hundred now go above 1,500 metres.",
         (8.8, 2, 3.8, 2.5), 18, "14213D", font="Calibri")                                              # not a brand font
    s.shapes.add_picture(logo("horizontal-full"), Inches(10.4), Inches(6.4), Inches(2.2), Inches(.85)).name = "Logo"   # stretched

    s = prs.slides.add_slide(prs.slide_layouts[6])
    text(s.shapes, "Title", "What we change in February", (.8, .6, 9, .8), 36, "14213D", True, "Arial")
    for i, (head, body) in enumerate([("Earlier start", "Vans leave at 05:30 on snow days"), ("One hub less", "Obergoat takes over from Mittelgoat"), ("Fewer calls", "The app tells couriers about closed roads")]):
        g = s.shapes.add_group_shape()
        card = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(.8 + i * 4), Inches(2), Inches(3.7), Inches(2.6))
        card.name, card.shadow.inherit = "Card", False
        card.fill.solid()
        card.fill.fore_color.rgb = RGBColor.from_string(("14213D", "152340", "7030A0")[i])                # almost the brand's blue, and a purple
        card.line.fill.background()
        text(g.shapes, "Card title", head, (1.1 + i * 4, 2.3, 3.1, .5), 22, "F7FAFC", True, "Arial")
        text(g.shapes, "Card text", body, (1.1 + i * 4, 3, 3.1, 1.2), 16, "F7FAFC", font="Arial")
    s.shapes.add_picture(logo("horizontal-full"), Inches(10.4), Inches(6.4), width=Inches(2.2)).rotation = -8      # turned
    prs.save(os.path.join(HERE, "off-brand-deck.pptx"))


if __name__ == "__main__":
    one_number()
    off_brand()
