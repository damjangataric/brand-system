"""The file check, run the way a colleague runs it: from the packaged brand, without brand-system."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
import zipfile

from helpers import EXAMPLE, REPO, copy_example, has, run

sys.dont_write_bytecode = True
import browser  # noqa: E402
import check_file  # noqa: E402

DECK = os.path.join(REPO, "examples", "off-brand-deck.pptx")
CAN_DRAW = has("PIL") and (has("cairosvg") or bool(shutil.which("rsvg-convert")) or bool(browser.find()))
W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def write(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def small_docx(path):
    """A Word file with one of each mistake: wrong font, wrong colour, wrong cell, pale text, a word to avoid."""
    run_ = lambda text, props="": f'<w:p><w:r><w:rPr>{props}</w:rPr><w:t>{text}</w:t></w:r></w:p>'
    body = (run_("We delight couriers.") + run_("Wrong font", '<w:rFonts w:ascii="Comic Sans MS" w:hAnsi="Comic Sans MS"/>') + run_("Wrong colour", '<w:color w:val="FF00AA"/>')
            + run_("Too pale", '<w:color w:val="CFE3EF"/>') + '<w:tbl><w:tr><w:tc><w:tcPr><w:shd w:val="clear" w:fill="00FF00"/></w:tcPr>' + run_("Cell") + "</w:tc></w:tr></w:tbl>")
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                   '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>')
        rel = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{}" Target="{}"/></Relationships>'
        z.writestr("_rels/.rels", rel.format("officeDocument", "word/document.xml"))
        z.writestr("word/_rels/document.xml.rels", rel.format("styles", "styles.xml"))
        z.writestr("word/styles.xml", f'<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial"/><w:color w:val="14213D"/><w:sz w:val="22"/></w:rPr></w:rPrDefault></w:docDefaults></w:styles>')
        z.writestr("word/document.xml", f"<w:document {W}><w:body>{body}</w:body></w:document>")
    return path


PAGE = """<!DOCTYPE html><html><head><title>t</title><style>
:root { --hot: #FF00AA; } h1 { color: var(--hot); font-family: "Comic Sans MS", sans-serif; }
body { font-family: Archivo, sans-serif; color: #14213D; background: #F7FAFC; } .note { color: #CFE3EF; }
</style></head><body><h1 id="ff00aa">A seamless climb</h1><p class="note">Too pale</p><a href="#FF00AA">#FF00AA</a></body></html>"""


class FromThePackAlone(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="brand-system-check-")
        r = run("package_brand.py", EXAMPLE, "-o", cls.tmp, "--no-zip", "--no-record")
        assert r.returncode == 0, r.stdout + r.stderr
        cls.pack = os.path.join(cls.tmp, "vertigoat-brand")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, True)

    def check(self, path, *args, **env):
        r = subprocess.run([sys.executable, os.path.join(self.pack, "scripts", "check_file.py"), path, *args], capture_output=True, text=True, timeout=120, env={**os.environ, **env})
        self.assertNotIn("Traceback", r.stderr)
        return r

    def report(self, path, code, *args, **env):
        r = self.check(path, "--json", *args, **env)
        self.assertEqual(r.returncode, code, r.stdout + r.stderr)
        return json.loads(r.stdout)

    def titles(self, report, level="must"):
        return "\n".join(f["title"] for f in report["findings"] if f["level"] == level)

    def file(self, name, text=None):
        path = os.path.join(tempfile.mkdtemp(dir=self.tmp), name)
        return write(path, text) if text is not None else path

    def test_every_mistake_in_the_deck_is_found(self):
        got = self.titles(self.report(DECK, 1))
        want = ["seamless", "Hard to read: #2F6096 text on #14213D", "#4F81BD (chart)", "#C0504D (chart)", "Calibri", "#152340 (fill) is almost", "#7030A0 (fill)"]
        if CAN_DRAW:
            want += ["is hard to see on its background", "is stretched", "is turned"]
        for w in want:
            self.assertIn(w, got)
        self.assertEqual(len(got.splitlines()), len(want), got)

    def test_corrected_deck_keeps_the_original_and_leaves_only_what_needs_a_person(self):
        path = self.file("deck.pptx")
        shutil.copyfile(DECK, path)
        with open(path, "rb") as fh:
            before = fh.read()
        after = self.report(path, 1, "--fix", "all")
        self.assertEqual(os.path.basename(after["copy"]), "deck-v2.pptx")
        with open(path, "rb") as fh:
            self.assertEqual(fh.read(), before, "the original was changed")
        left = {f["kind"] for f in after["after"]["findings"] if f["level"] == "must"}
        self.assertEqual(left, {"contrast", "word"} | ({"logo"} if CAN_DRAW else set()))
        r = self.check(path, "--fix", "all", "-o", after["copy"])
        self.assertEqual(r.returncode, 2, "an existing file must never be replaced")
        if has("pptx"):
            from pptx import Presentation
            self.assertEqual(len(Presentation(after["copy"]).slides), 3)

    def test_word_file(self):
        path = small_docx(self.file("plan.docx"))
        got = self.titles(self.report(path, 1))
        for w in ("Comic Sans MS", "#FF00AA (text)", "#00FF00", "Hard to read: #CFE3EF", "delight"):
            self.assertIn(w, got)
        after = self.report(path, 1, "--fix", "all")["after"]
        self.assertFalse([f for f in after["findings"] if f["kind"] in ("colour", "font")], after["findings"])

    def test_web_page_with_and_without_a_browser(self):
        for env in ({"BRAND_SYSTEM_BROWSER": "none"}, {}):
            path = self.file("page-v3.html", PAGE)
            got = self.titles(self.report(path, 1, **env))
            for w in ("Comic Sans MS", "#FF00AA", "seamless") + (("Hard to read: #CFE3EF",) if not env and browser.find() else ()):
                self.assertIn(w, got)
            out = self.report(path, 1, "--fix", "all", **env)["copy"]
            self.assertEqual(os.path.basename(out), "page-v4.html")
            with open(out, encoding="utf-8") as fh:
                fixed = fh.read()
            self.assertIn("--hot: #B84300", fixed)
            self.assertIn('<h1 id="ff00aa">', fixed, "only styles are corrected")
            self.assertIn('<a href="#FF00AA">#FF00AA</a>', fixed, "links and text stay")

    def test_the_brands_own_pieces_have_nothing_to_fix(self):
        own = [os.path.join(EXAMPLE, "assets", "templates", f) for f in ("road-notice.html", "one-number.pptx")]
        own += [os.path.join(EXAMPLE, "assets", "examples", f) for f in ("post-first-tries.html", "post-road-closed.html", "slide-winter-release.html")]
        for path in own:
            for env in ({"BRAND_SYSTEM_BROWSER": "none"},) + (({},) if path.endswith(".html") else ()):
                with self.subTest(os.path.basename(path), **env):
                    self.assertEqual(self.titles(self.report(path, 0, **env)), "")

    def test_a_font_inside_the_page_does_not_slow_the_check_down(self):
        path = self.file("big.html", PAGE.replace("<style>", '<style>@font-face { font-family: X; src: url("data:font/woff2;base64,' + "A" * 400000 + '"); }'))
        start = time.time()
        self.report(path, 1, BRAND_SYSTEM_BROWSER="none")
        self.assertLess(time.time() - start, 15)

    def test_what_it_cannot_do_it_says(self):
        for name, words in (("old.ppt", ".pptx"), ("sheet.xlsx", "can't check"), ("broken.pptx", "can't check")):
            r = self.check(self.file(name, "x"))
            self.assertEqual(r.returncode, 2)
            self.assertIn(words, r.stderr)
        self.assertEqual(self.check(os.path.join(self.tmp, "missing.pptx")).returncode, 2)

    @unittest.skipUnless(has("PIL"), "needs Pillow")
    def test_pictures_are_advice_only(self):
        from PIL import Image
        path = self.file("post.png")
        im = Image.new("RGB", (400, 400), "#14213D")
        im.paste("#7030A0", (0, 0, 400, 150))
        im.save(path)
        report = self.report(path, 0)
        self.assertFalse(report["exact"])
        self.assertIn("#7030A0", self.titles(report, "look"))
        self.assertIn("editable file", self.check(path, "--fix", "all").stderr)

    @unittest.skipUnless(has("pypdf"), "needs pypdf")
    def test_pdf_fonts_and_words(self):
        parts = [b"<</Type/Catalog/Pages 2 0 R>>", b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
                 b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 300]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
                 b"<</Length 47>>stream\nBT /F1 24 Tf 20 100 Td (A seamless route) Tj ET\nendstream",
                 b"<</Type/Font/Subtype/TrueType/BaseFont/ABCDEF+ComicSansMS/Encoding/WinAnsiEncoding>>"]
        data, at = b"%PDF-1.4\n", []
        for i, p in enumerate(parts, 1):
            at.append(len(data))
            data += b"%d 0 obj" % i + p + b"endobj\n"
        end = len(data)
        data += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % a for a in at) + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF" % end
        path = self.file("deck.pdf")
        with open(path, "wb") as fh:
            fh.write(data)
        r = self.check(path)
        self.assertIn("seamless", r.stdout)
        self.assertIn("Comic", r.stdout)
        self.assertIn("approximate", r.stdout)

    def test_the_pack_tells_claude_how(self):
        with open(os.path.join(self.pack, "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("is this on brand?", text.split("\n---", 1)[0])
        self.assertIn("## Check a finished file", text)
        self.assertLessEqual(len(json.loads(next(x for x in text.splitlines() if x.startswith("description: "))[13:])), 1024)


class Exceptions(unittest.TestCase):
    def test_the_owner_can_allow_something_with_a_reason(self):
        pack = copy_example(self)
        page = write(os.path.join(os.path.dirname(pack), "page.html"), PAGE)
        for kind, value in (("colour", "#ff00aa"), ("font", "Comic Sans"), ("word", "Seamless")):
            r = run("brand_edit.py", "allow", pack, kind, value, "--reason", "Partner campaign")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotEqual(run("brand_edit.py", "allow", pack, "colour", "pink", "--reason", "x").returncode, 0)
        self.assertNotEqual(run("brand_edit.py", "allow", pack, "word", "delight", "--reason", " ").returncode, 0)
        with open(os.path.join(pack, "brand.json"), encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["decisions"]["allowedInFiles"][0]["value"], "#FF00AA")
        out = run("check_file.py", page, "--brand", pack).stdout
        self.assertNotIn("#FF00AA (", out.split("FINE")[0])
        self.assertNotIn("avoid", out.split("FINE")[0])
        self.assertIn("Partner campaign", out)
        self.assertEqual(run("brand_edit.py", "disallow", pack, "colour", "#FF00AA").returncode, 0)
        self.assertIn("#FF00AA", run("check_file.py", page, "--brand", pack).stdout.split("FINE")[0])


class DarkBrand(unittest.TestCase):
    def test_office_files_still_get_dark_text_on_light(self):
        pack = copy_example(self)
        run("brand_edit.py", "set", pack, "tokens.defaultTheme", "dark")
        want = [f.get("fix") for f in json.loads(run("check_file.py", DECK, "--brand", EXAMPLE, "--json").stdout)["findings"]]
        self.assertEqual([f.get("fix") for f in json.loads(run("check_file.py", DECK, "--brand", pack, "--json").stdout)["findings"]], want)


class Browsers(unittest.TestCase):
    @unittest.skipUnless(browser.find(), "needs a browser")
    def test_a_browser_that_does_not_start_is_passed_over(self):
        """Ubuntu 24 blocks the sandbox of a Chromium from outside its packages, while Chrome next to it works."""
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        os.chmod(write(os.path.join(tmp, "chromium"), "#!/bin/sh\nexit 1\n"), 0o755)
        page = write(os.path.join(tmp, "page.html"), PAGE)
        r = run("check_file.py", page, "--brand", EXAMPLE, env={"PATH": tmp + os.pathsep + os.environ["PATH"]})
        self.assertIn("opened in a browser", r.stdout, r.stderr)


class Names(unittest.TestCase):
    def test_next_version_in_the_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = lambda n: os.path.join(tmp, n)
            self.assertEqual(check_file.next_name(p("a.pptx")), p("a-v2.pptx"))
            write(p("a-v2.pptx"), "")
            self.assertEqual(check_file.next_name(p("a.pptx")), p("a-v3.pptx"))


if __name__ == "__main__":
    unittest.main()
