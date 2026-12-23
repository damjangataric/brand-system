"""v0.3.0 backgrounds: the brand's own image adapted per use, with text kept off the image; solid backgrounds."""
import os
import unittest

from helpers import copy_example, has, run

from brandlib import load_pack, read_json  # noqa: E402
from check_system import check_backgrounds  # noqa: E402


def make_cover(path):
    """A dark 6:1 banner with a bright shape on the right and a 'text' block on the left, like a finished cover."""
    import numpy as np
    from PIL import Image
    a = np.zeros((200, 1200, 3), np.uint8)
    a[:, :] = (4, 4, 6)
    yy, xx = np.mgrid[0:200, 0:1200]
    a[((xx - 1000) ** 2 / 150 ** 2 + (yy - 100) ** 2 / 60 ** 2) < 1] = (255, 150, 20)
    a[80:120, 300:700] = (255, 255, 255)        # baked-in headline
    Image.fromarray(a).save(path)


@unittest.skipUnless(has("PIL") and has("numpy"), "needs Pillow and numpy")
class AdaptImage(unittest.TestCase):
    def setUp(self):
        self.pack = copy_example(self)
        self.img = os.path.join(os.path.dirname(self.pack), "cover.png")
        make_cover(self.img)

    def test_uses_get_images_and_light_pages_stay_solid(self):
        r = run("adapt_background.py", self.pack, self.img, "--name", "cover", "--remove", "0.24,0.38,0.6,0.62",
                "--uses", "slide-title,doc-cover,letterhead")
        self.assertEqual(r.returncode, 0, r.stderr)
        items = {b["id"]: b for b in read_json(os.path.join(self.pack, "brand.json"))["backgrounds"]["items"]}
        self.assertEqual(items["cover-slide-title"]["layout"], "beside")
        self.assertEqual(items["cover-slide-title"]["theme"], "dark")
        self.assertEqual(items["solid-letterhead-light"]["layout"], "solid")
        self.assertIn("original without text", r.stdout)
        self.assertEqual(run("validate_brand.py", self.pack).returncode, 0)
        self.assertFalse([i for i in check_backgrounds(load_pack(self.pack)) if i["severity"] == "error"])

    def test_text_area_is_solid_and_image_sits_on_the_other_side(self):
        from PIL import Image
        import numpy as np
        run("adapt_background.py", self.pack, self.img, "--name", "cover", "--uses", "slide-title")
        b = next(x for x in read_json(os.path.join(self.pack, "brand.json"))["backgrounds"]["items"] if x["id"] == "cover-slide-title")
        a = np.asarray(Image.open(os.path.join(self.pack, b["file"])).convert("RGB"), np.int16)
        clear = int(a.shape[1] * b["textArea"]["box"][2])
        self.assertLess(a[:, :clear].max(), 40)             # text area: the image's dark edge colour, nothing bright
        self.assertGreater(a[:, clear:].max(), 200)         # the bright shape is kept, on the image side

    def test_cleaning_removes_baked_in_text(self):
        from PIL import Image
        import numpy as np
        run("adapt_background.py", self.pack, self.img, "--name", "c", "--remove", "0.24,0.38,0.6,0.62", "--uses", "social-cover",
            "--focus", "0.4,0.5")
        a = np.asarray(Image.open(os.path.join(self.pack, "assets/backgrounds/c-social-cover.png")).convert("RGB"), np.int16)
        self.assertLess((a.sum(-1) > 700).sum(), 50)        # the white headline is gone


class Solid(unittest.TestCase):
    def test_solid_style(self):
        pack = copy_example(self)
        r = run("backgrounds.py", pack, "--style", "solid", "--sizes", "1920x1080")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(run("validate_brand.py", pack).returncode, 0)


if __name__ == "__main__":
    unittest.main()
