"""Several brands on one computer and one account: separate packs, separate skills, nothing shared."""
import hashlib
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

from helpers import REPO, copy_example, run

sys.path.insert(0, os.path.join(REPO, "brand-system", "scripts"))
from brandlib import read_json  # noqa: E402
from init_brand import slugify  # noqa: E402


def digest(folder):
    out = {}
    for root, _, files in os.walk(folder):
        for f in files:
            path = os.path.join(root, f)
            with open(path, "rb") as fh:
                out[os.path.relpath(path, folder)] = hashlib.sha256(fh.read()).hexdigest()
    return out


def text(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class SeveralBrands(unittest.TestCase):
    def setUp(self):
        self.first = copy_example(self)
        self.home = os.path.dirname(self.first)
        self.second = os.path.join(self.home, "hive")

    def add_hive(self):
        r = run("init_brand.py", self.second, "--name", "Hive")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Vertigoat", r.stdout)
        for args in (("color", self.second, "amber", "#E8A317"), ("color", self.second, "brown", "#3B2414"),
                     ("derive", self.second, "--primary", "brown", "--accent", "amber", "--dark")):
            r = run("brand_edit.py", *args)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_second_brand_leaves_the_first_untouched(self):
        before = digest(self.first)
        self.add_hive()
        for script in ("refresh.py", "check_system.py"):
            run(script, self.second)
        run("draft.py", "start", self.second)
        run("draft.py", "discard", self.second)
        run("package_brand.py", self.second, "-o", os.path.join(self.home, "dist"))
        self.assertEqual(before, digest(self.first))

    def test_both_skills_install_side_by_side(self):
        self.add_hive()
        dist, skills = os.path.join(self.home, "dist"), os.path.join(self.home, "skills")
        for pack in (self.first, self.second):
            r = run("package_brand.py", pack, "-o", dist, "--audience", "team")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for f in sorted(os.listdir(dist)):
            if f.endswith(".skill"):
                with zipfile.ZipFile(os.path.join(dist, f)) as z:
                    z.extractall(skills)
        self.assertEqual(sorted(os.listdir(skills)), ["hive-brand", "vertigoat-brand"])
        for name, other, folder in (("Hive", "Vertigoat", "hive-brand"), ("Vertigoat", "Hive", "vertigoat-brand")):
            md = text(skills, folder, "SKILL.md")
            self.assertIn(f"name: {folder}\n", md)
            self.assertIn("## If several brand packs are installed", md)
            self.assertIn(f"If the choice isn't {name}, ignore this skill.", md)
            for f in ("SKILL.md", "TEAM.md", "brand.json", os.path.join("css", "brand.css")):
                self.assertNotIn(other.lower(), text(skills, folder, f).lower(), f"{folder}/{f}")
        colours = [set(re.findall(r"#[0-9A-Fa-f]{6}", text(skills, f, "css", "brand.css"))) for f in ("hive-brand", "vertigoat-brand")]
        self.assertIn("#3B2414", colours[0])
        self.assertNotIn("#3B2414", colours[1])
        self.assertNotIn("#14213D", colours[0])

    def test_names_that_would_collide_are_refused(self):
        r = run("init_brand.py", self.second, "--name", "VertiGoat")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--slug", r.stderr)
        self.assertFalse(os.path.exists(self.second))
        self.assertEqual(run("init_brand.py", self.second, "--name", "VertiGoat", "--slug", "vertigoat-events").returncode, 0)

    def test_a_pack_never_goes_inside_or_over_another(self):
        before = digest(self.first)
        for folder in (self.first, os.path.join(self.first, "hive"), os.path.join(self.first, "assets", "hive")):
            r = run("init_brand.py", folder, "--name", "Hive")
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("Vertigoat", r.stderr)
        self.assertEqual(before, digest(self.first))

    def test_a_draft_is_not_another_brand(self):
        run("draft.py", "start", self.first)
        r = run("init_brand.py", self.second, "--name", "Hive")
        self.assertEqual(r.stdout.count("Vertigoat"), 1, r.stdout)

    def test_dashboard_offers_another_brand(self):
        run("refresh.py", self.first)
        self.assertIn("Add another brand, separate from ${s.brand.name}", text(self.first, "dashboard.html"))


class ShortNames(unittest.TestCase):
    def test_names_outside_plain_latin(self):
        for name, slug in (("Плави воз", "plavi-voz"), ("Чаробна кафа", "carobna-kafa"), ("Đorđe Šta", "djordje-sta"),
                           ("Müller & Söhne", "muller-sohne"), ("Łódź", "lodz"), ("ĐURĐEVAK", "djurdjevak"),
                           ("Hive", "hive"), ("Hillside Coffee Co.", "hillside-coffee-co")):
            self.assertEqual(slugify(name), slug)

    def test_a_name_without_latin_letters_asks_for_one(self):
        tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, tmp, True)
        r = run("init_brand.py", os.path.join(tmp, "a"), "--name", "東京")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--slug", r.stderr)
        r = run("init_brand.py", os.path.join(tmp, "a"), "--name", "東京", "--slug", "tokyo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read_json(os.path.join(tmp, "a", "brand.json"))["brand"]["slug"], "tokyo")


if __name__ == "__main__":
    unittest.main()
