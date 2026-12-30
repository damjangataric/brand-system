"""The dashboard's header and its 60-30-10 colour balance."""
import json
import os
import re
import sys
import tempfile
import unittest

from helpers import EXAMPLE, REPO, copy_example, has, run

sys.path.insert(0, os.path.join(REPO, "brand-system", "scripts"))
import browser  # noqa: E402
from brandlib import contrast  # noqa: E402


def rendered(pack, tmp):
    out = os.path.join(tmp, "dashboard.html")
    r = run("render_dashboard.py", pack, "-o", out)
    assert r.returncode == 0, r.stdout + r.stderr
    with open(out, encoding="utf-8") as fh:
        html = fh.read()

    def const(name):
        return json.loads(re.search(rf"^const {name} = (.*);$", html, re.M).group(1))
    state, pics, slots = const("STATE"), const("PICS"), const("SLOTS")
    roles = {t: [{**{k: v for k, v in r.items() if k != "on"}, **r["on"][t]} for r in const("ROLES")] for t in const("THEMES")}
    for item in [x for rs in roles.values() for x in rs] + [x for s in slots.values() for x in s["items"]]:
        assert not item.get("src") or pics[item["src"]].startswith("data:image/"), item
    state["test"] = {"roles": roles, "slots": slots, "logos": const("LOGOS")}
    return state, const("THEMES"), roles[state["defaultTheme"]]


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

    def test_it_opens_in_the_brands_default_theme(self):
        pack = copy_example(self)
        for theme, page in (("light", "#F7FAFC"), ("dark", "#14213D")):
            r = run("brand_edit.py", "set", pack, "tokens.defaultTheme", theme)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            state, themes, roles = rendered(pack, os.path.dirname(pack))
            self.assertEqual(state["defaultTheme"], theme)
            self.assertEqual(themes[theme]["--bg"], page)
            self.assertEqual(roles[0]["bg"], page, "the logo sits on the theme's own page colour")
            out = os.path.join(os.path.dirname(pack), "dashboard.html")
            if browser.find():
                with browser.Page(out, 1200, 900) as p:
                    self.assertEqual(p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()"), page)
                    self.assertEqual(p.evaluate("[...document.querySelectorAll('.lbl')].map(x => x.textContent).find(x => x.includes('default'))"), theme.capitalize() + " · default")
                    p.evaluate("document.documentElement.dataset.theme = 'light'; document.getElementById('tgl').click()")
                    self.assertNotEqual(p.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--bg').trim()"), page, "the switch works, also after the frame wrote its own theme")

    def test_logos_follow_the_theme(self):
        state = rendered(copy_example(self), tempfile.mkdtemp())[0]["test"]
        files = {t: [r["src"].split("/")[-1] for r in rs] for t, rs in state["roles"].items()}
        self.assertEqual(files["light"], ["horizontal-full.svg", "vertical-full.svg", "symbol-full.svg", "favicon.svg"])
        self.assertEqual(files["dark"], ["horizontal-negative.svg", "vertical-full.svg", "symbol-negative.svg", "favicon.svg"])
        self.assertEqual([r.get("missing") for r in state["roles"]["dark"]], [None, "dark", None, None])
        self.assertEqual([r["bg"] for r in state["roles"]["dark"]], ["#14213D", "#F7FAFC", "#14213D", "#14213D"], "a logo without a dark version stays on light")
        for theme, other in (("light", "dark"), ("dark", "light")):
            self.assertEqual(state["slots"][theme]["for"], other)
            self.assertEqual([x["label"] for x in state["slots"][theme]["items"]], [f"On {other}", f"Small, on {other}", "Single colour"])
            shown = [x["src"] for x in state["slots"][theme]["items"][:2]]
            self.assertFalse(set(shown) & {r["src"] for r in state["roles"][theme]}, "nothing is there twice")

    def test_a_logo_without_a_dark_version_never_sits_on_dark(self):
        pack = copy_example(self)
        path = os.path.join(pack, "brand.json")
        with open(path, encoding="utf-8") as fh:
            brand = json.load(fh)
        brand["logo"]["variants"] = [v for v in brand["logo"]["variants"] if v["colour"] != "negative"]
        brand["tokens"]["defaultTheme"] = "dark"
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(brand, fh)
        fav = os.path.join(pack, brand["logo"]["favicon"]["svg"])
        with open(fav, encoding="utf-8") as fh:
            svg = fh.read()
        with open(fav, "w", encoding="utf-8") as fh:
            fh.write(re.sub(r"<rect [^>]*/>", "", svg, count=1))   # no plate of its own any more
        tmp = os.path.dirname(pack)
        state, _, roles = rendered(pack, tmp)
        for item in roles + [state["test"]["logos"]["dark"]]:
            self.assertEqual((item["bg"], item["missing"]), ("#F7FAFC", "dark"))
        if browser.find():
            with browser.Page(os.path.join(tmp, "dashboard.html"), 1200, 900) as p:
                self.assertEqual(p.evaluate("[...document.querySelectorAll('.role .gap')].length"), 4)
                self.assertEqual(p.evaluate("getComputedStyle(document.querySelector('.logo.on-tile')).backgroundColor"), "rgb(247, 250, 252)")
                p.evaluate("document.getElementById('tgl').click()")
                self.assertEqual(p.evaluate("document.querySelectorAll('.role .gap, .logo.on-tile').length"), 0)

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

    @unittest.skipUnless(has("PIL"), "needs Pillow")
    def test_pictures_stay_sharp_and_the_page_stays_light(self):
        """Pictures are up to 260px high on the page, so 520 pixels are needed on a high-density screen."""
        import base64
        import io
        from PIL import Image, ImageDraw
        from render_dashboard import thumb_uri

        def shown(im, name, **options):
            path = os.path.join(tmp, name)
            im.save(path, **options)
            uri = thumb_uri(path)
            data = base64.b64decode(uri.split(",")[1])
            return Image.open(io.BytesIO(data)), len(data), os.path.getsize(path)
        with tempfile.TemporaryDirectory() as tmp:
            lines = Image.new("RGB", (1920, 1080), "#FFFFFF")
            draw = ImageDraw.Draw(lines)
            for y in range(0, 1080, 9):
                draw.line((0, y, 1920, y), fill="#14213D")
            for name, im in (("table.png", lines.quantize(8)), ("full.png", lines)):
                out, size, before = shown(im, name)
                self.assertGreaterEqual(out.height, 520, name)
                self.assertLessEqual(size, before, name)
            photo = Image.effect_noise((1600, 1200), 90).convert("RGB")
            # A colour table can't be shrunk as it is: whole lines would go missing instead of getting lighter
            noise = photo.convert("L").quantize(256)
            ImageDraw.Draw(noise).rectangle((0, 0, 1600, 600), fill=0)
            for x in range(0, 1600, 7):
                ImageDraw.Draw(noise).line((x, 0, x, 600), fill=255)
            out = shown(noise, "lines.png")[0].convert("L")
            row = out.crop((0, 100, out.width, 101)).tobytes()
            self.assertLess(out.width, 1600)
            self.assertGreater(len(set(row)), 8, "lines were dropped or kept whole, not blended")
            for name in ("photo.png", "photo.jpg"):
                out, size, before = shown(photo, name)
                self.assertGreaterEqual(out.height, 520, name)
                self.assertLess(size, before, name)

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
