"""Thin lines around a logo: found by "Check me", and prevented when a logo comes out of a PDF."""
import os
import shutil
import sys
import unittest
import zlib

from helpers import EXAMPLE, REPO, copy_example, has, run

sys.path.insert(0, os.path.join(REPO, "brand-system", "scripts"))
from logo_edges import clean_edges, edge_line, hidden_blocks  # noqa: E402

LETTER = '<path fill="#FFF" d="M30 30h40v10h-40z"/>'
STACKED = [("#14213D", "#FF6B1A")]


def logo(body, head=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 341 102">{head}{body}{LETTER}</svg>'


class HiddenBlocks(unittest.TestCase):
    def test_stacked_blocks_are_found_however_they_are_drawn(self):
        for name, svg in {
            "rects": logo('<rect x="10" y="10" width="300" height="80" fill="#14213D"/><rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>'),
            "slightly larger underneath": logo('<rect x="10" y="10" width="300.5" height="80.4" fill="#14213D"/><rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>'),
            "part of one path with letters": logo('<path fill="#14213D" d="M0 0C2 2 4 4 5 5zM10 10H310V90H10ZM20 20v5h5z"/><polygon fill="#FF6B1A" points="10,10 310,10 310,90 10,90"/>'),
            "relative path, classes and a moved group": logo('<path class="a" d="m10,10 300,0 0,80 -300,0z"/><g transform="translate(10 10) scale(2)"><rect class="b" width="150" height="40"/></g>',
                                                               "<style>.a,.c{fill:#14213d}.b{fill:#ff6b1a;stroke:none}</style>"),
        }.items():
            self.assertEqual(hidden_blocks(svg), STACKED, name)

    def test_other_logos_are_left_alone(self):
        for name, svg in {
            "one block": logo('<rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>'),
            "side by side": logo('<rect x="10" y="10" width="150" height="80" fill="#14213D"/><rect x="160" y="10" width="150" height="80" fill="#FF6B1A"/>'),
            "a frame": logo('<rect x="0" y="0" width="320" height="100" fill="#14213D"/><rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>'),
            "outline only": logo('<rect x="10" y="10" width="300" height="80" fill="none"/><rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>'),
            "not readable": "<svg", "strange path": logo('<path d="M10 10 L"/><path d="Z 5 5"/>'),
        }.items():
            self.assertEqual(hidden_blocks(svg), [], name)
        folder = os.path.join(EXAMPLE, "assets", "logo")
        for f in os.listdir(folder):
            if f.endswith(".svg"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    self.assertEqual(hidden_blocks(fh.read()), [], f)

    def test_check_me_names_the_file_and_leaves_it_alone(self):
        pack = copy_example(self)
        path = os.path.join(pack, "assets", "logo", "horizontal-full.svg")
        svg = logo('<rect x="10" y="10" width="300" height="80" fill="#14213D"/><rect x="10" y="10" width="300" height="80" fill="#FF6B1A"/>')
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        r = run("check_system.py", pack)
        self.assertIn("logo 'horizontal-full' has a #14213D block hidden under the #FF6B1A one", r.stdout)
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(fh.read(), svg)


HONEY, BLACK = (255, 176, 0), (0, 0, 0)


def layers():
    """The colour picture and transparency layer of a logo as a PDF holds them: the layer reaches a pixel further."""
    from PIL import Image, ImageDraw
    colour, mask = Image.new("RGB", (300, 120), BLACK), Image.new("L", (300, 120), 0)
    ImageDraw.Draw(colour).rectangle((100, 20, 260, 90), fill=HONEY)
    d = ImageDraw.Draw(mask)
    d.rectangle((100, 20, 261, 91), fill=110)
    d.rectangle((100, 20, 260, 90), fill=255)
    d.ellipse((10, 20, 80, 90), fill=255)   # a black shape, which is meant to be black
    return colour, mask


@unittest.skipUnless(has("PIL"), "needs Pillow")
class EdgePixels(unittest.TestCase):
    def fringed(self):
        colour, mask = layers()
        colour.putalpha(mask)
        return colour

    def test_the_line_is_found_and_cleaned_without_touching_the_shape(self):
        im = self.fringed()
        self.assertEqual(edge_line(im), ("#000000", "#FFB000"))
        clean = clean_edges(im)
        self.assertIsNone(edge_line(clean))
        self.assertEqual(clean.getchannel("A").tobytes(), im.getchannel("A").tobytes())
        self.assertEqual(clean.getpixel((261, 50)), HONEY + (110,))
        self.assertEqual(clean.getpixel((45, 50)), BLACK + (255,))

    def test_smooth_edges_shadows_and_touching_shapes_are_left_alone(self):
        from PIL import Image, ImageDraw, ImageFilter
        big = Image.new("RGBA", (1200, 480), HONEY + (0,))
        d = ImageDraw.Draw(big)
        d.rectangle((403, 81, 1042, 365), fill=HONEY + (255,))
        d.rectangle((203, 81, 402, 365), fill=BLACK + (255,))
        d.polygon([(20, 400), (190, 400), (100, 90)], fill=BLACK + (255,))
        smooth = big.resize((300, 120), Image.LANCZOS)
        self.assertIsNone(edge_line(smooth))
        shadow = Image.new("RGBA", big.size, BLACK + (0,))
        ImageDraw.Draw(shadow).rectangle((420, 100, 1060, 390), fill=BLACK + (150,))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        shadow.alpha_composite(big)
        self.assertIsNone(edge_line(shadow.resize((300, 120), Image.LANCZOS)))
        self.assertIsNone(edge_line(shadow))
        for root in ("logo", "favicon", "elements"):
            for f in os.listdir(os.path.join(EXAMPLE, "assets", root)):
                if f.endswith(".png"):
                    self.assertIsNone(edge_line(Image.open(os.path.join(EXAMPLE, "assets", root, f))), f)

    def test_check_me_warns_for_png_and_for_a_picture_inside_an_svg(self):
        import base64
        pack = copy_example(self)
        png = os.path.join(os.path.dirname(pack), "logo.png")
        self.fringed().save(png)
        with open(png, "rb") as fh:
            data = base64.b64encode(fh.read()).decode()
        with open(os.path.join(pack, "assets", "logo", "vertical-full.svg"), "w", encoding="utf-8") as fh:
            fh.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 120"><image width="300" height="120" href="data:image/png;base64,{data}"/></svg>')
        self.assertEqual(run("brand_edit.py", "logo", pack, png, "--layout", "horizontal", "--colour", "full", "--id", "from-pdf").returncode, 0)
        out = run("check_system.py", pack).stdout
        for vid in ("vertical-full", "from-pdf"):
            self.assertIn(f"logo '{vid}' has a thin #000000 line along the edge of its #FFB000 shape", out)

    @unittest.skipUnless(shutil.which("pdfimages") and has("pypdf"), "needs pdfimages and pypdf")
    def test_a_logo_from_a_pdf_comes_out_clean(self):
        from PIL import Image
        tmp = os.path.dirname(copy_example(self))
        pdf, images = os.path.join(tmp, "book.pdf"), os.path.join(tmp, "images")
        colour, mask = layers()
        page = b"q 300 0 0 120 0 0 cm /Im0 Do Q"

        def picture(im, space, extra=b""):
            data = zlib.compress(im.tobytes())
            return b"<</Type/XObject/Subtype/Image/Width 300/Height 120/BitsPerComponent 8/ColorSpace/" + space + b"/Filter/FlateDecode" + extra + b"/Length %d>>stream\n" % len(data) + data + b"\nendstream"
        objects = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
                   b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 120]/Contents 4 0 R/Resources<</XObject<</Im0 5 0 R>>>>>>",
                   b"<</Length %d>>stream\n" % len(page) + page + b"\nendstream", picture(colour, b"DeviceRGB", b"/SMask 6 0 R"), picture(mask, b"DeviceGray")]
        out, offsets = b"%PDF-1.4\n", []
        for i, o in enumerate(objects, 1):
            offsets.append(len(out))
            out += b"%d 0 obj" % i + o + b"\nendobj\n"
        start = len(out)
        out += b"xref\n0 7\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % n for n in offsets) + b"trailer<</Size 7/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % start
        with open(pdf, "wb") as fh:
            fh.write(out)
        r = run("ingest.py", pdf, "-o", os.path.join(tmp, "c.json"), "--images", images)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        made = [f for f in os.listdir(images) if f.endswith("-transparent.png")]
        self.assertEqual(len(made), 1, os.listdir(images))
        im = Image.open(os.path.join(images, made[0]))
        self.assertEqual((im.mode, im.getpixel((261, 50)), im.getpixel((180, 91))), ("RGBA", HONEY + (110,), HONEY + (110,)))
        self.assertIsNone(edge_line(im))


if __name__ == "__main__":
    unittest.main()
