"""The fictional ACME brand is the reference pack: these are the numbers CONTRIBUTING.md promises."""
import json
import os
import tempfile
import unittest
import zipfile

from helpers import ACME, run


class ExampleBrand(unittest.TestCase):
    def test_validates(self):
        r = run("validate_brand.py", ACME)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("valid", r.stdout)

    def test_example_carries_no_local_packaging_record(self):
        """Packaging the example (releases, docs, tests) must not write a 'sharing' record into the repo copy."""
        with open(os.path.join(ACME, "brand.json"), encoding="utf-8") as fh:
            self.assertNotIn("sharing", json.load(fh))

    def test_check_me_finds_no_errors_and_ten_warnings(self):
        r = run("check_system.py", ACME, "--json")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        result = json.loads(r.stdout)
        warnings = [i for i in result["issues"] if i["severity"] != "error"]
        self.assertEqual(result["errors"], 0)
        self.assertEqual(len(warnings), 10, [i["text"] for i in warnings])

    def test_scores_professional_at_83_percent(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "state.json")
            r = run("score_coverage.py", ACME, "-o", out)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            with open(out, encoding="utf-8") as fh:
                state = json.load(fh)
        self.assertEqual(state["tier"]["label"], "Professional")
        self.assertEqual(state["progress"]["percent"], 83)
        self.assertTrue(state["verified"])

    def test_packages_a_brand_skill(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = run("package_brand.py", ACME, "-o", tmp, "--no-record")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            zpath = os.path.join(tmp, "acme-brand-v0.6.0.skill")
            self.assertTrue(os.path.exists(zpath))
            with zipfile.ZipFile(zpath) as z:
                names = z.namelist()
                skill_md = z.read("acme-brand/SKILL.md").decode("utf-8")
        self.assertTrue(skill_md.startswith("---\nname: acme-brand\n"))
        self.assertIn('version: "0.6.0"', skill_md.split("\n---", 1)[0])
        self.assertIn("generated-by: \"brand-system", skill_md.split("\n---", 1)[0])
        self.assertIn("acme-brand/css/brand.css", names)
        self.assertIn("acme-brand/brand.json", names)
        fonts = [n for n in names if n.lower().endswith((".otf", ".ttf", ".woff", ".woff2"))]
        self.assertEqual(fonts, [], "font files must never be bundled")


if __name__ == "__main__":
    unittest.main()
