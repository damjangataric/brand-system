"""v0.4.0: finished examples, drawn scenes and brand elements travel with the pack, and the pack tells Claude to look at them."""
import json
import os
import re
import shutil
import unittest

from helpers import copy_example, has, run
import browser  # noqa: E402
from brandlib import load_pack, read_json, write_json  # noqa: E402


def package(test, pack):
    out = os.path.join(os.path.dirname(pack), "dist")
    r = run("package_brand.py", pack, "-o", out, "--no-record")
    test.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    dest = os.path.join(out, "vertigoat-brand")
    with open(os.path.join(dest, "SKILL.md"), encoding="utf-8") as fh:
        return dest, fh.read(), r.stdout


def dashboard(test, pack):
    out = os.path.join(os.path.dirname(pack), "dashboard.html")
    r = run("render_dashboard.py", pack, "-o", out)
    test.assertEqual(r.returncode, 0, r.stdout + r.stderr)
    with open(out, encoding="utf-8") as fh:
        html = fh.read()
    return out, {n: json.loads(re.search(rf"^const {n} = (.*);$", html, re.M).group(1)) for n in ("SHOW", "BGS", "STATE")}


class Dashboard(unittest.TestCase):
    """Everything the owner adds is pictured, or the page says how many more there are."""

    @unittest.skipUnless(has("PIL"), "needs Pillow")
    def test_imagery_is_pictured_with_what_it_teaches(self):
        pack = copy_example(self)
        photo = os.path.join(os.path.dirname(pack), "Road at dusk.png")
        shutil.copyfile(os.path.join(pack, "assets", "backgrounds", "hairpins-light-1080x1350.png"), photo)
        for take in ("First words", "The road leads the eye up"):   # adding it again replaces it
            r = run("showcase.py", "imagery", pack, photo, "--take", take)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("Tell the owner where it went", r.stdout)
        plain = "assets/backgrounds/ridges-dark-1080x1350.png"      # a path alone, as packs had it before
        self.assertEqual(run("brand_edit.py", "add", pack, "imagery.examples", plain).returncode, 0)
        out, page = dashboard(self, pack)
        self.assertEqual([(e["label"], e["take"]) for e in page["SHOW"]["imagery"]], [("Road at dusk", "The road leads the eye up"), ("Ridges dark", "")])
        if browser.find():
            with browser.Page(out, 1200, 900) as p:
                self.assertEqual(p.evaluate("document.querySelector('.showcase h2').textContent"), "Examples, imagery and elements")
                self.assertEqual(p.evaluate("[...document.querySelectorAll('.shots.style img')].filter(i => i.naturalWidth).length"), 2)
        _, text, _ = package(self, pack)
        self.assertIn("- Example: `assets/imagery/road-at-dusk.png`. The road leads the eye up", text)
        self.assertEqual(run("showcase.py", "remove", pack, "imagery", plain).returncode, 0)
        self.assertEqual(len(read_json(os.path.join(pack, "brand.json"))["imagery"]["examples"]), 1)

    def test_more_than_fits_is_said(self):
        pack = copy_example(self)
        path = os.path.join(pack, "brand.json")
        m = read_json(path)
        items = m["examples"]["items"]
        m["examples"]["items"] = [{**items[0], "id": f"piece-{i}"} for i in range(14)]
        write_json(path, m)
        out, page = dashboard(self, pack)
        self.assertEqual((len(page["SHOW"]["examples"]), page["SHOW"]["more"]), (12, {"examples": 2, "imagery": 0, "elements": 0}))
        if browser.find():
            with browser.Page(out, 1200, 900) as p:
                self.assertEqual(p.evaluate("document.querySelector('.more').textContent"), "And 2 more in the brand pack")

    def test_backgrounds_are_shown_once_each_with_a_name_the_owner_knows(self):
        pack = copy_example(self)
        path = os.path.join(pack, "brand.json")
        m = read_json(path)
        sample = m["backgrounds"]["items"][0]
        m["backgrounds"]["items"] += [
            {**sample, "id": "solid-letterhead-light", "style": "solid", "colors": {"base": "#FF6B1A", "ink": "#FF6B1A", "opacity": 0}},
            {**sample, "id": "solid-slide-content-light", "style": "solid", "colors": {"base": "#F7FAFC", "ink": "#F7FAFC", "opacity": 0}}]
        write_json(path, m)
        names = [(b["label"], b["theme"], b["own"]) for b in dashboard(self, pack)[1]["BGS"]]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual({b[1] for b in names[:2]}, {"light", "dark"}, "both themes come first")
        orange = next(p.split(".")[-1] for p, t in load_pack(pack).base.items() if p.startswith("color.brand.") and t["$value"].get("hex", "").upper() == "#FF6B1A")
        for want in (("Ridges", "dark", False), ("Hairpins", "light", False), ("Symbol", "dark", False), (orange.capitalize(), "light", True), ("Plain", "light", False)):
            self.assertIn(want, names)


class Pack(unittest.TestCase):
    def test_pack_carries_every_file_it_names(self):
        dest, text, _ = package(self, copy_example(self))
        named = set(re.findall(r"`(assets/[^`]+)`", text))
        self.assertTrue(any(n.startswith("assets/examples/") for n in named))
        self.assertTrue(any(n.startswith("assets/elements/") for n in named))
        for n in named:
            self.assertTrue(os.path.exists(os.path.join(dest, n)), n)
        self.assertIn("Look first", text)
        self.assertEqual(os.path.exists(os.path.join(dest, "overview.png")), has("PIL"))
        self.assertEqual("`overview.png`" in text, has("PIL"))

    def test_example_sources_only_use_files_in_the_pack(self):
        dest, _, _ = package(self, copy_example(self))
        folder = os.path.join(dest, "assets", "examples")
        for fn in (f for f in os.listdir(folder) if f.endswith(".html")):
            with open(os.path.join(folder, fn), encoding="utf-8") as fh:
                for ref in re.findall(r'(?:src|href)="([^"]+)"', fh.read()):
                    self.assertTrue(os.path.exists(os.path.normpath(os.path.join(folder, ref))), f"{fn}: {ref}")

    def test_a_pack_without_examples_still_asks_for_an_idea_and_says_what_is_missing(self):
        pack = copy_example(self)
        path = os.path.join(pack, "brand.json")
        m = read_json(path)
        for k in ("examples", "elements", "backgrounds"):
            m[k] = {}
        write_json(path, m)
        _, text, out = package(self, pack)
        self.assertIn("Find the idea before the layout", text)
        self.assertNotIn("overview.png", text)
        self.assertNotIn("### Finished examples", text)
        self.assertIn("no finished examples in this pack", out)

    def test_packs_from_before_still_validate(self):
        pack = copy_example(self)
        path = os.path.join(pack, "brand.json")
        m = read_json(path)
        m.pop("examples")
        m.pop("elements")
        write_json(path, m)
        for script in ("validate_brand.py", "score_coverage.py", "render_dashboard.py"):
            r = run(script, pack)
            self.assertEqual(r.returncode, 0, script + r.stdout + r.stderr)


class Elements(unittest.TestCase):
    def test_add_as_proposal_then_confirm(self):
        pack = copy_example(self)
        svg = os.path.join(os.path.dirname(pack), "x.svg")
        with open(svg, "w", encoding="utf-8") as fh:
            fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 9 9"><text>hi</text></svg>')
        r = run("showcase.py", "element", pack, "corner", "--dark", svg, "--use", "Marks a corner", "--generated")
        self.assertEqual(r.returncode, 0, r.stderr)
        item = next(e for e in read_json(os.path.join(pack, "brand.json"))["elements"]["items"] if e["id"] == "corner")
        self.assertIn("generated", item)
        texts = [i["text"] for i in json.loads(run("check_system.py", pack, "--json").stdout)["issues"]]
        self.assertTrue(any("corner" in t and "light theme" in t for t in texts), texts)
        self.assertTrue(any("corner" in t and "live text" in t for t in texts), texts)
        r = run("brand_edit.py", "confirm", pack, "--elements")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        item = next(e for e in read_json(os.path.join(pack, "brand.json"))["elements"]["items"] if e["id"] == "corner")
        self.assertNotIn("generated", item)

    def test_a_draft_carries_examples_and_elements(self):
        pack = copy_example(self)
        run("draft.py", "start", pack)
        run("showcase.py", "remove", pack + "-draft", "element", "waypoint")
        run("showcase.py", "remove", pack + "-draft", "example", "link-hiring")
        r = run("draft.py", "accept", pack)
        self.assertIn("elements, examples", r.stdout)
        m = read_json(os.path.join(pack, "brand.json"))
        self.assertNotIn("waypoint", [e["id"] for e in m["elements"]["items"]])
        self.assertNotIn("link-hiring", [e["id"] for e in m["examples"]["items"]])


@unittest.skipUnless(has("PIL"), "needs Pillow")
class Images(unittest.TestCase):
    def picture(self, pack, name, top, bottom):
        from PIL import Image
        im = Image.new("RGB", (400, 500), bottom)
        im.paste(top, (0, 0, 400, 250))
        path = os.path.join(os.path.dirname(pack), name)
        im.save(path)
        return path

    def test_example_keeps_its_idea_and_size(self):
        pack = copy_example(self)
        img = self.picture(pack, "My Post.png", "#14213D", "#FF6B1A")
        r = run("showcase.py", "example", pack, img, "--type", "social post", "--idea", "An idea")
        self.assertEqual(r.returncode, 0, r.stderr)
        e = read_json(os.path.join(pack, "brand.json"))["examples"]["items"][-1]
        self.assertEqual((e["id"], e["file"], e["size"], e["idea"]), ("my-post", "assets/examples/my-post.png", "400x500", "An idea"))

    def test_scene_is_refused_when_text_would_be_hard_to_read(self):
        pack = copy_example(self)
        img = self.picture(pack, "scene.png", "#14213D", "#FF6B1A")
        before = read_json(os.path.join(pack, "brand.json"))
        bad = run("showcase.py", "background", pack, img, "--theme", "dark", "--text", "top", "--clear", "0.8")
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("4.5:1 needed", bad.stderr)
        self.assertEqual(before, read_json(os.path.join(pack, "brand.json")))
        good = run("showcase.py", "background", pack, img, "--theme", "dark", "--text", "top", "--clear", "0.5")
        self.assertEqual(good.returncode, 0, good.stderr)
        self.assertEqual(json.loads(run("check_system.py", pack, "--json").stdout)["errors"], 0)

    def test_scene_without_a_text_area_says_so(self):
        pack = copy_example(self)
        img = self.picture(pack, "full.png", "#FF6B1A", "#FF6B1A")
        self.assertEqual(run("showcase.py", "background", pack, img, "--theme", "dark", "--text", "none").returncode, 0)
        _, text, _ = package(self, pack)
        self.assertRegex(text, r"\| nowhere on it \| `assets/backgrounds/full\.png`")


if __name__ == "__main__":
    unittest.main()
