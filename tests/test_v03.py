"""v0.3.0: kept warnings, the dashboard hub's step info, and team packaging."""
import json
import os
import tempfile
import unittest

from helpers import SKILL, copy_example, run

from brandlib import load_pack, read_json  # noqa: E402
from check_system import run_checks  # noqa: E402
from score_coverage import score  # noqa: E402


def first_warning(pack):
    return next(i for v in run_checks(load_pack(pack)).values() for i in v if i["severity"] == "warning")


class KeepWarning(unittest.TestCase):
    def test_kept_warning_stops_counting_but_stays_visible(self):
        pack = copy_example(self)
        before = score(load_pack(pack))["checks"]
        w = first_warning(pack)
        r = run("brand_edit.py", "accept", pack, w["id"], "--reason", "The brand book says so")
        self.assertEqual(r.returncode, 0, r.stderr)
        after = score(load_pack(pack))["checks"]
        self.assertEqual(after["warnings"], before["warnings"] - 1)
        self.assertEqual(after["accepted"], 1)
        kept = [i for i in after["issues"] if i.get("accepted")]
        self.assertEqual(kept[0]["reason"], "The brand book says so")

    def test_ids_are_stable_across_runs(self):
        pack = copy_example(self)
        self.assertEqual(first_warning(pack)["id"], first_warning(pack)["id"])

    def test_unknown_id_is_refused(self):
        pack = copy_example(self)
        r = run("brand_edit.py", "accept", pack, "nope1234", "--reason", "x")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("no current check-me finding", r.stderr)

    def test_errors_cannot_be_kept(self):
        pack = copy_example(self)
        m = read_json(os.path.join(pack, "brand.json"))
        m["logo"]["variants"][0]["file"] = "assets/logo/missing.svg"
        with open(os.path.join(pack, "brand.json"), "w", encoding="utf-8") as fh:
            json.dump(m, fh)
        err = next(i for v in run_checks(load_pack(pack)).values() for i in v if i["severity"] == "error")
        r = run("brand_edit.py", "accept", pack, err["id"], "--reason", "x")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("can't be accepted", r.stderr)


class Hub(unittest.TestCase):
    def test_every_step_has_hub_info(self):
        """Each criterion that can show up in Next needs why, minutes, what to prepare and a kind."""
        rules = read_json(os.path.join(SKILL, "rules", "coverage.json"))
        steps = read_json(os.path.join(SKILL, "rules", "next-steps.json"))["steps"]
        for c in rules["categories"]:
            for k in c["criteria"]:
                if "check" in k["test"]:
                    continue
                self.assertIn(k["id"], steps, k["id"])
                self.assertIn(steps[k["id"]]["kind"], ("upload", "decision", "info"))
                for key in ("why", "prepare", "minutes"):
                    self.assertTrue(steps[k["id"]].get(key), f"{k['id']} has no {key}")

    def test_next_steps_carry_a_prompt(self):
        pack = copy_example(self)
        for n in score(load_pack(pack))["nextAll"]:
            self.assertTrue(n.get("prompt"), n)
            self.assertIn("Vertigoat", n["prompt"])

    def test_refresh_records_what_changed(self):
        pack = copy_example(self)
        run("refresh.py", pack)
        run("brand_edit.py", "accept", pack, first_warning(pack)["id"], "--reason", "x")
        r = run("refresh.py", pack)
        self.assertIn("warnings", r.stdout)
        self.assertIn("warnings", read_json(os.path.join(pack, "state.json"))["changed"])


class TeamPackage(unittest.TestCase):
    def test_team_pack_has_guide_and_records_sharing(self):
        pack = copy_example(self)
        run("brand_edit.py", "set", pack, "brand.name", "Hillside Coffee Co.")    # a name that ends in a full stop
        out = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, out, True)
        r = run("package_brand.py", pack, "-o", out, "--audience", "team", "--owner", "Maya")
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(out, "vertigoat-brand", "TEAM.md"), encoding="utf-8") as fh:
            guide = fh.read()
        self.assertIn("Maya owns", guide)
        self.assertNotIn("Co..", guide)
        self.assertIn('"Use the Hillside Coffee Co. brand unless I name another."', guide)
        self.assertNotIn("turn it off", guide)
        with open(os.path.join(out, "vertigoat-brand", "SKILL.md"), encoding="utf-8") as fh:
            self.assertIn("## If several brand packs are installed", fh.read())
        sharing = read_json(os.path.join(pack, "brand.json"))["sharing"]
        self.assertEqual(sharing["audience"], "team")
        self.assertEqual(run("validate_brand.py", pack).returncode, 0)

    def test_solo_pack_has_no_team_guide(self):
        pack = copy_example(self)
        out = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, out, True)
        run("package_brand.py", pack, "-o", out)
        self.assertFalse(os.path.exists(os.path.join(out, "vertigoat-brand", "TEAM.md")))


if __name__ == "__main__":
    unittest.main()
