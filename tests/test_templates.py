"""Templates: what is fixed stays fixed, the limits hold, and the pack works alone."""
import json
import os
import shutil
import sys
import tempfile
import unittest
import zipfile

from helpers import EXAMPLE, SCRIPTS, copy_example, has, run

sys.dont_write_bytecode = True
import templates  # noqa: E402
from brandlib import load_pack  # noqa: E402

BRIEFS = [{"headline": "Road closed until", "time": "14:00.", "detail": "Above Obergoat.", "height": "2,140 m"},
          {"headline": "Pass open\nagain since", "time": "06:15.", "detail": "Klaus & co. are through. <Chains> until noon.", "height": "1,870 m"},
          {"headline": "Snow on the Čičak", "time": "Slow.", "detail": "Allow twenty minutes more.", "height": "2,310 m"}]
NUMBERS = [{"topic": "Couriers, May", "number": "41%", "meaning": "fewer calls about closed roads.", "source": "Support desk"},
           {"topic": "Resorts", "number": "7", "meaning": "new ones since January.", "source": "Sales, Q1"},
           {"topic": "Routes", "number": "2 h", "meaning": "saved per van,\nper week.", "source": "Route data"}]


class Fill(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="brand-system-templates-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.n = 0

    def at(self, name):
        return os.path.join(self.tmp, name)

    def fill(self, tid, values, out, pack=EXAMPLE, *more):
        self.n += 1
        path = self.at(f"values-{self.n}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(values, fh)
        return run("templates.py", "fill", tid, path, "-o", self.at(out), "--brand", pack, *more)

    def verify(self, tid, name, pack=EXAMPLE):
        return run("templates.py", "verify", tid, self.at(name), "--brand", pack)

    def test_three_posts_keep_everything_that_is_fixed(self):
        seen = set()
        for i, v in enumerate(BRIEFS):
            r = self.fill("road-notice", v, f"post-{i}.html")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn("Doesn't fit", r.stdout)
            seen.add(templates.html_skeleton(self.at(f"post-{i}.html"), False))
            with open(self.at(f"post-{i}.html"), encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("Check the app before you drive.<br>It knows sooner than this post.", text)
            self.assertNotIn('src="..', text)
            self.assertNotIn('url("..', text)
            self.assertEqual({p["id"]: p["text"] for p in templates.html_parts(text) if p["kind"] == "slot"}, v)
        self.assertEqual(len(seen), 1)

    @unittest.skipUnless(has("pptx"), "needs python-pptx")
    def test_three_slides_keep_everything_that_is_fixed(self):
        for i, v in enumerate(NUMBERS):
            r = self.fill("one-number", v, f"s{i}.pptx")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            parts = {p["id"]: p["text"] for p in templates.pptx_parts(self.at(f"s{i}.pptx"))}
            self.assertEqual(parts, {**v, "how-we-count": "On the day means before midnight, snow included."})
        self.assertEqual(*[templates.pptx_skeleton(self.at(f"s{i}.pptx")) for i in (0, 2)])

    @unittest.skipUnless(has("pptx"), "needs python-pptx")
    def test_a_changed_slide_is_noticed(self):
        from pptx import Presentation
        from pptx.util import Pt
        self.fill("one-number", NUMBERS[0], "s.pptx")
        for change in ("move", "text", "size", "logo"):
            prs = Presentation(self.at("s.pptx"))
            by = {s.name: s for s in prs.slides[0].shapes}
            if change == "move":
                by["Logo"].left += 9000
            elif change == "text":
                by["exact:how-we-count"].text_frame.paragraphs[0].runs[0].text = "Roughly."
            elif change == "logo":
                by["Logo"]._element.getparent().remove(by["Logo"]._element)
            else:
                prs.slides[0].shapes.add_textbox(0, 0, Pt(90), Pt(20)).text_frame.text = "New"
            prs.save(self.at("changed.pptx"))
            with self.subTest(change):
                self.assertEqual(self.verify("one-number", "changed.pptx").returncode, 1)

    def test_limits(self):
        for change, words in (({"headline": "x" * 25}, "limit is 24"), ({"detail": ""}, "is missing"), ({"logo": "y"}, "isn't a part"), ({"audience": "For all"}, "word for word")):
            r = self.fill("road-notice", {**BRIEFS[0], **change}, "no.html")
            self.assertEqual(r.returncode, 2)
            self.assertIn(words, r.stderr)
            self.assertFalse(os.path.exists(self.at("no.html")))
        self.assertEqual(self.fill("road-notice", BRIEFS[0], "yes.html").returncode, 0)
        self.assertEqual(self.fill("road-notice", BRIEFS[0], "yes.html").returncode, 2, "never replace a file")
        self.assertIn("road-notice, one-number", self.fill("nothing", {}, "x.html").stderr)

    def test_changes_by_hand_are_noticed(self):
        self.fill("road-notice", BRIEFS[0], "post.html")
        with open(self.at("post.html"), encoding="utf-8") as fh:
            good = fh.read()
        for a, b in (("It knows sooner", "It knows later"), ("color: #FF6B1A", "color: #FF0000"), ('alt="Vertigoat"', 'alt="Vertigoat" style="width:90px"'), (BRIEFS[0]["detail"], "x" * 91)):
            self.assertIn(a, good)
            with open(self.at("changed.html"), "w", encoding="utf-8") as fh:
                fh.write(good.replace(a, b, 1))
            self.assertEqual(self.verify("road-notice", "changed.html").returncode, 1, b)
        self.assertEqual(self.verify("road-notice", "post.html").returncode, 0)

    def test_works_from_the_pack_alone(self):
        r = run("package_brand.py", EXAMPLE, "-o", self.tmp, "--no-zip", "--no-record", "--audience", "team")
        self.assertEqual(r.returncode, 0, r.stderr)
        pack = self.at("vertigoat-brand")
        import subprocess
        with open(self.at("v.json"), "w", encoding="utf-8") as fh:
            json.dump(BRIEFS[0], fh)
        r = subprocess.run([sys.executable, "-B", os.path.join(pack, "scripts", "templates.py"), "fill", "road-notice", self.at("v.json"), "-o", self.at("p.html")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(pack, "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        for w in ("## Templates", "`headline`: What happened, up to 24 characters", 'Word for word: "For couriers"', "assets/templates/one-number.pptx"):
            self.assertIn(w, text)
        with open(os.path.join(pack, "TEAM.md"), encoding="utf-8") as fh:
            self.assertIn('Fill in the Road notice template', fh.read())


class Add(unittest.TestCase):
    PAGE = ('<!DOCTYPE html><html><body style="font-family: Archivo, sans-serif; color: #14213D; background: #F7FAFC"><h1 data-slot="title">Title</h1>'
            '<p data-slot="extra">Extra</p><img data-slot="photo" src="photo.png" alt=""><small data-exact="legal">Vertigoat &amp; Sons</small></body></html>')

    def setUp(self):
        self.pack = copy_example(self)
        self.dir = os.path.dirname(self.pack)
        self.page = os.path.join(self.dir, "mine.html")
        with open(self.page, "w", encoding="utf-8") as fh:
            fh.write(self.PAGE)
        shutil.copyfile(os.path.join(EXAMPLE, "assets", "favicon", "favicon-32.png"), os.path.join(self.dir, "photo.png"))

    def add(self, slots, *more, **kw):
        path = os.path.join(self.dir, "slots.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(slots, fh)
        return run("templates.py", "add", self.pack, kw.get("file", self.page), "--id", "mine", "--name", "Mine", "--use-for", "Tests", "--slots", path, *more)

    SLOTS = [{"id": "title", "max": 20}, {"id": "extra", "optional": True}, {"id": "photo", "optional": True}]

    def test_add_confirm_fill_remove(self):
        r = self.add(self.SLOTS, "--generated")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = templates.template(load_pack(self.pack), "mine")
        self.assertEqual(t["exact"], [{"id": "legal", "text": "Vertigoat & Sons"}])
        self.assertEqual(t["slots"][2]["kind"], "image")
        self.assertIn("mine", run("brand_edit.py", "confirm", self.pack, "--templates").stdout)
        values, out = os.path.join(self.dir, "v.json"), os.path.join(self.dir, "out.html")
        with open(values, "w", encoding="utf-8") as fh:
            json.dump({"title": "New", "photo": "photo.png"}, fh)
        r = run("templates.py", "fill", "mine", values, "-o", out, "--brand", self.pack)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(out, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn('<p data-slot="extra"></p>', text, "the template's example text must not slip through")
        self.assertIn('src="data:image/png;base64,', text)
        self.assertEqual(run("templates.py", "remove", self.pack, "mine").returncode, 0)
        self.assertEqual(run("validate_brand.py", self.pack).returncode, 0)

    def test_add_refuses_what_would_not_work(self):
        for slots, words in ((self.SLOTS[:2], "is marked in the file"), (self.SLOTS + [{"id": "ghost"}], "isn't marked"), ([{"id": "title", "max": 2}] + self.SLOTS[1:], "already longer")):
            r = self.add(slots)
            self.assertEqual(r.returncode, 2)
            self.assertIn(words, r.stderr)
        self.assertIsNone(next((t for t in load_pack(self.pack).m("templates.items") if t["id"] == "mine"), None))

    def test_add_says_when_the_template_itself_is_off_brand(self):
        with open(self.page, "w", encoding="utf-8") as fh:
            fh.write(self.PAGE.replace("#14213D", "#7030A0"))
        self.assertIn("#7030A0", self.add(self.SLOTS).stdout)

    @unittest.skipUnless(has("pptx") and has("PIL"), "needs python-pptx and Pillow")
    def test_a_picture_on_a_slide_is_cropped_and_never_stretched(self):
        from PIL import Image
        from pptx import Presentation
        from pptx.util import Inches
        prs = Presentation()
        s = prs.slides.add_slide(prs.slide_layouts[6])
        for name, size in (("old.png", (100, 100)), ("wide.png", (400, 100))):
            Image.new("RGB", size, "#14213D").save(os.path.join(self.dir, name))
        s.shapes.add_picture(os.path.join(self.dir, "old.png"), 0, 0, Inches(2), Inches(2)).name = "slot:photo"
        deck = os.path.join(self.dir, "deck.pptx")
        prs.save(deck)
        self.assertEqual(self.add([{"id": "photo"}], file=deck).returncode, 0)
        values, out = os.path.join(self.dir, "v.json"), os.path.join(self.dir, "out.pptx")
        with open(values, "w", encoding="utf-8") as fh:
            json.dump({"photo": "wide.png"}, fh)
        r = run("templates.py", "fill", "mine", values, "-o", out, "--brand", self.pack)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        pic = Presentation(out).slides[0].shapes[0]
        self.assertEqual((pic.width, pic.height), (Inches(2), Inches(2)))
        self.assertAlmostEqual(pic.crop_left, .375, 3)

    def test_a_draft_carries_templates(self):
        sys.path.insert(0, SCRIPTS)
        from brandlib import CATEGORY_PARTS
        self.assertIn("templates", CATEGORY_PARTS)
        with zipfile.ZipFile(os.path.join(EXAMPLE, "assets", "templates", "one-number.pptx")) as z:
            self.assertIsNone(z.testzip())


if __name__ == "__main__":
    unittest.main()
