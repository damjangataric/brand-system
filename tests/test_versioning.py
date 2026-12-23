"""Every file the user downloads has a version in its name, and one version never stands for two different brands."""
import json
import os
import shutil
import tempfile
import unittest
import zipfile

from helpers import copy_example, run


def read_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


class Versioning(unittest.TestCase):
    def setUp(self):
        self.pack = copy_example(self)
        self.out = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.out, True)

    def package(self):
        r = run("package_brand.py", self.pack, "-o", self.out)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r.stdout

    def skills(self):
        return sorted(f for f in os.listdir(self.out) if f.endswith(".skill"))

    def version(self):
        return read_json(os.path.join(self.pack, "brand.json"))["brand"]["version"]

    def test_unchanged_brand_keeps_its_version(self):
        self.package()
        self.assertNotIn("changed since", self.package())
        self.assertEqual(self.skills(), ["vertigoat-brand-v1.0.0.skill"])

    def test_changed_brand_gets_a_new_version_and_the_same_skill_name(self):
        self.package()
        run("brand_edit.py", "color", self.pack, "sky", "#3A7CA5")
        self.assertIn("so this is v1.0.1", self.package())
        self.assertEqual(self.skills(), ["vertigoat-brand-v1.0.0.skill", "vertigoat-brand-v1.0.1.skill"])
        with zipfile.ZipFile(os.path.join(self.out, "vertigoat-brand-v1.0.1.skill")) as z:
            self.assertEqual({n.split("/")[0] for n in z.namelist()}, {"vertigoat-brand"})
            head = z.read("vertigoat-brand/SKILL.md").decode("utf-8").split("\n---", 1)[0]
            self.assertEqual(json.loads(z.read("vertigoat-brand/brand.json").decode("utf-8"))["brand"]["version"], "1.0.1")
        self.assertIn("name: vertigoat-brand\n", head)
        self.assertIn('version: "1.0.1"', head)
        self.assertEqual(run("validate_brand.py", self.pack).returncode, 0)
        self.assertNotIn("changed since", self.package())

    def test_changed_asset_counts_as_a_change(self):
        self.package()
        logo_dir = os.path.join(self.pack, "assets", "logo")
        with open(os.path.join(logo_dir, sorted(os.listdir(logo_dir))[0]), "a", encoding="utf-8") as fh:
            fh.write("\n<!-- edited -->\n")
        self.package()
        self.assertEqual(self.version(), "1.0.1")

    def test_a_version_the_owner_raised_is_left_alone(self):
        self.package()
        run("brand_edit.py", "log", self.pack, "New palette", "--bump", "minor")
        self.package()
        self.assertEqual(self.version(), "1.1.0")

    def test_pack_from_before_fingerprints_uses_the_dates(self):
        path = os.path.join(self.pack, "brand.json")
        m = read_json(path)
        m["sharing"] = {"packaged": "2026-12-01", "version": "1.0.0", "audience": "solo"}
        m["brand"]["updated"] = "2026-12-05"
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(m, fh)
        self.package()
        self.assertEqual(self.version(), "1.0.1")

    def test_source_copy_is_dated_and_holds_the_open_draft(self):
        self.assertEqual(run("draft.py", "start", self.pack).returncode, 0)
        r = run("save_copy.py", self.pack, "-o", self.out)
        self.assertEqual(r.returncode, 0, r.stderr)
        name = os.path.basename(r.stdout.strip())
        self.assertRegex(name, r"^vertigoat-source-v1\.0\.0-\d{4}-\d\d-\d\d-\d{6}\.zip$")
        with zipfile.ZipFile(os.path.join(self.out, name)) as z:
            self.assertIn("vertigoat/brand.json", z.namelist())
            self.assertIn("vertigoat-draft/brand.json", z.namelist())

    def test_dashboard_copy(self):
        r = run("save_copy.py", self.pack, "-o", self.out, "--dashboard")
        self.assertRegex(os.path.basename(r.stdout.strip()), r"^vertigoat-dashboard-v1\.0\.0-[\d-]+\.html$")


if __name__ == "__main__":
    unittest.main()
