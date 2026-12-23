"""One test per bug found in testing, so each stays fixed (see commit 7fcb668 and the v0.2.x releases)."""
import os
import re
import unittest

from helpers import EXAMPLE, copy_example, has, run

import backgrounds  # noqa: E402  (helpers puts the skill's scripts on sys.path)
from brandlib import load_pack  # noqa: E402
from check_system import check_logo  # noqa: E402


class BackgroundTile(unittest.TestCase):
    def test_symbol_tile_is_seamless(self):
        """Clipped symbol fragments: the tile needs one centre symbol plus one on each corner."""
        svg = backgrounds.pattern("symbol", 1920, 1080, "#000000", 0.06, symbol_uri="data:image/svg+xml;base64,AA==")
        self.assertEqual(len(re.findall(r"<image ", svg)), 5)


class Derive(unittest.TestCase):
    def test_hex_instead_of_a_colour_name_gives_a_clear_error(self):
        """derive crashed when given a hex value; it must name the colours it accepts."""
        pack = copy_example(self)
        r = run("brand_edit.py", "derive", pack, "--primary", "#14213D", "--force")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("is not a brand colour name", r.stderr)
        self.assertNotIn("Traceback", r.stderr)


class CheckMeLogo(unittest.TestCase):
    def test_flags_logo_colours_outside_the_palette(self):
        pack = copy_example(self)
        path = os.path.join(pack, "assets", "logo", "symbol-full.svg")
        with open(path, encoding="utf-8") as fh:
            svg = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg.replace('fill="#14213D"', 'fill="#123456"'))
        texts = [i["text"] for i in check_logo(load_pack(pack))]
        self.assertTrue(any("symbol-full" in t and "outside the palette" in t and "#123456" in t for t in texts), texts)

    def test_flags_live_text_in_a_logo(self):
        pack = copy_example(self)
        path = os.path.join(pack, "assets", "logo", "wordmark-full.svg")
        with open(path, encoding="utf-8") as fh:
            svg = fh.read()
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg.replace("</svg>", '<text x="0" y="0" font-size="20">vertigoat</text></svg>'))
        texts = [i["text"] for i in check_logo(load_pack(pack))]
        self.assertTrue(any("wordmark-full" in t and "live text" in t for t in texts), texts)

    def test_example_logos_stay_inside_the_palette(self):
        texts = [i["text"] for i in check_logo(load_pack(EXAMPLE))]
        self.assertFalse(any("outside the palette" in t for t in texts), texts)

    @unittest.skipUnless(has("PIL"), "needs Pillow")
    def test_flags_a_transparent_touch_icon(self):
        """iOS fills transparent pixels of apple-touch-icon.png with black."""
        from PIL import Image
        pack = copy_example(self)
        Image.new("RGBA", (180, 180), (0, 0, 0, 0)).save(os.path.join(pack, "assets", "favicon", "apple-touch-icon.png"))
        texts = [i["text"] for i in check_logo(load_pack(pack))]
        self.assertTrue(any("apple-touch-icon.png has transparent pixels" in t for t in texts), texts)

    @unittest.skipUnless(has("PIL"), "needs Pillow")
    def test_example_touch_icon_is_full_bleed(self):
        from PIL import Image
        im = Image.open(os.path.join(EXAMPLE, "assets", "favicon", "apple-touch-icon.png")).convert("RGBA")
        self.assertEqual(im.getextrema()[3][0], 255)


if __name__ == "__main__":
    unittest.main()
