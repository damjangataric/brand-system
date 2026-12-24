"""The dashboard's header and its 60-30-10 colour balance."""
import json
import os
import re
import sys
import tempfile
import unittest

from helpers import EXAMPLE, REPO, run

sys.path.insert(0, os.path.join(REPO, "brand-system", "scripts"))
from brandlib import contrast  # noqa: E402


def rendered(pack, tmp):
    out = os.path.join(tmp, "dashboard.html")
    r = run("render_dashboard.py", pack, "-o", out)
    assert r.returncode == 0, r.stdout + r.stderr
    with open(out, encoding="utf-8") as fh:
        html = fh.read()

    def const(name):
        return json.loads(re.search(rf"^const {name} = (.*);$", html, re.M).group(1))
    return const("STATE"), const("THEMES"), const("ROLES")


class DashboardLook(unittest.TestCase):
    def brand(self, tmp, primary, accent, derive=True):
        pack = os.path.join(tmp, "pack")
        run("init_brand.py", pack, "--name", "Test")
        run("brand_edit.py", "color", pack, "main", primary)
        run("brand_edit.py", "color", pack, "hi", accent)
        if derive:
            r = run("brand_edit.py", "derive", pack, "--primary", "main", "--accent", "hi", "--dark")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return rendered(pack, tmp)[1]

    def test_titles_dates_and_next_steps_read_easily(self):
        with tempfile.TemporaryDirectory() as tmp:
            rendered(EXAMPLE, tmp)
            with open(os.path.join(tmp, "dashboard.html"), encoding="utf-8") as fh:
                html = fh.read()
        self.assertNotIn("text-transform: uppercase", html)
        self.assertIn(".cols > :first-child { grid-row: 1 / span 2; }", html)
        self.assertIn("esc(day(d.date))", html)
        self.assertIn('role="switch" aria-checked="${cur === "dark"}"', html)
        self.assertIn("Updated ${esc(day(s.generated))}", html)

    def test_symbol_logo_keeps_the_name_beside_it(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(rendered(EXAMPLE, tmp)[0]["logoHasName"], {"light": False, "dark": False})

    def test_logo_that_spells_the_name_stands_alone(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = os.path.join(tmp, "pack")
            run("init_brand.py", pack, "--name", "Vertigoat")
            run("brand_edit.py", "logo", pack, os.path.join(EXAMPLE, "assets", "logo", "horizontal-full.svg"),
                "--layout", "horizontal", "--colour", "full", "--background", "light", "--id", "horizontal-full", "--primary")
            self.assertTrue(rendered(pack, tmp)[0]["logoHasName"]["light"])

    def test_four_logo_versions_with_where_to_use_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            roles = rendered(EXAMPLE, tmp)[2]
        self.assertEqual([r["role"] for r in roles], ["primary", "secondary", "brandmark", "favicon"])
        for r in roles:
            self.assertTrue(r["src"] and r["use"], r["role"])

    def test_secondary_logo_is_the_other_arrangement(self):
        logos = os.path.join(EXAMPLE, "assets", "logo")
        for first, second in (("horizontal", "vertical"), ("vertical", "horizontal")):
            with tempfile.TemporaryDirectory() as tmp:
                pack = os.path.join(tmp, "pack")
                run("init_brand.py", pack, "--name", "Test")
                run("brand_edit.py", "logo", pack, os.path.join(logos, first + "-full.svg"), "--layout", first, "--colour", "full", "--primary", "--min-size", "96")
                roles = rendered(pack, tmp)[2]
                self.assertEqual([bool(r.get("src")) for r in roles], [True, False, False, False])
                self.assertEqual(roles[0]["min"], "96px")
                run("brand_edit.py", "logo", pack, os.path.join(logos, second + "-full.svg"), "--layout", second, "--colour", "full")
                after = rendered(pack, tmp)[2]
                self.assertTrue(after[1]["src"])
                self.assertNotEqual(after[1]["src"], after[0]["src"])

    def test_example_uses_its_own_blues(self):
        with tempfile.TemporaryDirectory() as tmp:
            light = rendered(EXAMPLE, tmp)[1]["light"]
        self.assertEqual([light[k] for k in ("--badge", "--badge-ink", "--tint", "--shade-2", "--action")],
                         ["#14213D", "#FF6B1A", "#CFE3EF", "#2F6096", "#FF6B1A"])

    def test_middle_shade_is_never_a_shade_of_the_accent(self):
        with tempfile.TemporaryDirectory() as tmp:
            pack = os.path.join(tmp, "pack")
            run("init_brand.py", pack, "--name", "Test")
            for name, colour in (("bark", "#3B2A20"), ("clay", "#C96F4A"), ("brick", "#B5462F")):
                run("brand_edit.py", "color", pack, name, colour)
            r = run("brand_edit.py", "derive", pack, "--primary", "bark", "--accent", "clay")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertNotIn(rendered(pack, tmp)[1]["light"]["--shade-2"], ("#C96F4A", "#B5462F"))

    def test_text_stays_readable_for_other_brands(self):
        for primary, accent in (("#241E19", "#FCAB01"), ("#F2C230", "#1D3D8F"), ("#1B7F79", "#E4572E"), ("#D9D9D9", "#EEEEEE")):
            for derive in (False, True):
                with tempfile.TemporaryDirectory() as tmp:
                    for name, v in self.brand(tmp, primary, accent, derive).items():
                        for fg, bg in (("--text", "--tint"), ("--on-badge", "--badge"), ("--badge-ink", "--badge"), ("--on-action", "--action")):
                            self.assertGreaterEqual(contrast(v[fg], v[bg]), 4.5, (primary, derive, name, fg, bg))
                        self.assertGreaterEqual(contrast(v["--muted-on-tint"], v["--tint"]), 7, (primary, derive, name))
                        self.assertGreaterEqual(contrast(v["--tick"], v["--bg"]), 3, (primary, derive, name))
                        self.assertGreaterEqual(contrast(v["--tick-on-tint"], v["--tint"]), 3, (primary, derive, name))
                        self.assertGreaterEqual(contrast(v["--line-on-tint"], v["--tint"]), 1.5, (primary, derive, name))
                        self.assertGreaterEqual(contrast(v["--bar"], v["--line-on-tint"]), 3, (primary, derive, name))


if __name__ == "__main__":
    unittest.main()
