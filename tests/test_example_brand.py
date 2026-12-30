"""Vertigoat, the fictional example brand, is the reference pack: these are the numbers CONTRIBUTING.md promises."""
import json
import os
import tempfile
import unittest
import zipfile

from helpers import EXAMPLE, run


class ExampleBrand(unittest.TestCase):
    def test_validates(self):
        r = run("validate_brand.py", EXAMPLE)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("valid", r.stdout)

    def test_example_carries_no_local_packaging_record(self):
        """Packaging the example (releases, docs, tests) must not write a 'sharing' record into the repo copy."""
        with open(os.path.join(EXAMPLE, "brand.json"), encoding="utf-8") as fh:
            self.assertNotIn("sharing", json.load(fh))

    def test_check_me_finds_no_errors_and_one_warning(self):
        r = run("check_system.py", EXAMPLE, "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        result = json.loads(r.stdout)
        warnings = [i for i in result["issues"] if i["severity"] != "error"]
        self.assertEqual(result["errors"], 0)
        self.assertEqual(len(warnings), 1, [i["text"] for i in warnings])

    def test_scores_professional_at_85_percent(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "state.json")
            r = run("score_coverage.py", EXAMPLE, "-o", out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as fh:
                state = json.load(fh)
        self.assertEqual(state["tier"]["label"], "Professional")
        self.assertEqual(state["progress"]["percent"], 85)
        self.assertTrue(state["verified"])

    def test_packages_a_brand_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("package_brand.py", EXAMPLE, "-o", tmp, "--no-record")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            zpath = os.path.join(tmp, "vertigoat-brand-v1.2.0.skill")
            self.assertTrue(os.path.exists(zpath))
            with zipfile.ZipFile(zpath) as z:
                names = z.namelist()
                skill_md = z.read("vertigoat-brand/SKILL.md").decode("utf-8")
        self.assertTrue(skill_md.startswith("---\nname: vertigoat-brand\n"))
        self.assertIn('version: "1.2.0"', skill_md.split("\n---", 1)[0])
        self.assertIn("generated-by: \"brand-system", skill_md.split("\n---", 1)[0])
        self.assertIn("vertigoat-brand/css/brand.css", names)
        self.assertIn("vertigoat-brand/brand.json", names)
        fonts = [n for n in names if n.lower().endswith((".otf", ".ttf", ".woff", ".woff2"))]
        self.assertTrue(all("/assets/fonts/archivo-" in n for n in fonts), "only the open-licensed brand font travels with the pack")
        self.assertIn("vertigoat-brand/assets/fonts/OFL.txt", names, "an open font needs its licence next to it")


if __name__ == "__main__":
    unittest.main()
