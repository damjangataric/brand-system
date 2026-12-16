"""SKILL.md frontmatter and plugin manifests: a broken one fails here, not on someone's install."""
import json
import os
import re
import unittest

from helpers import REPO, SKILL


def frontmatter(path):
    """The top-level keys of a SKILL.md frontmatter block (simple YAML: key: value, and nested metadata)."""
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    if not m:
        raise AssertionError(f"{path}: no frontmatter block")
    data, parent = {}, None
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        key, _, value = line.strip().partition(":")
        value = value.strip()
        if value[:1] in "\"'" and value[-1:] == value[:1]:
            value = value[1:-1]
        if line.startswith((" ", "\t")) and parent:
            data[parent][key] = value
        else:
            data[key] = value if value else {}
            parent = key if not value else None
    return data


def read_json(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as fh:
        return json.load(fh)


class Manifests(unittest.TestCase):
    def setUp(self):
        self.fm = frontmatter(os.path.join(SKILL, "SKILL.md"))
        self.plugin = read_json(".claude-plugin", "plugin.json")
        self.market = read_json(".claude-plugin", "marketplace.json")

    def test_skill_frontmatter(self):
        self.assertEqual(self.fm.get("name"), "brand-system")
        desc = self.fm.get("description", "")
        self.assertTrue(desc, "description is empty")
        self.assertLessEqual(len(desc), 1024, "description is over the 1024-character limit")
        self.assertNotIn("<", desc)
        allowed = {"name", "description", "license", "allowed-tools", "metadata", "compatibility"}
        self.assertEqual(set(self.fm) - allowed, set(), "keys Claude apps refuse on upload")

    def test_plugin_points_at_the_skill(self):
        self.assertEqual(self.plugin["name"], "brand-system")
        for rel in self.plugin["skills"]:
            self.assertTrue(os.path.exists(os.path.join(REPO, rel, "SKILL.md")), rel)

    def test_versions_agree(self):
        entry = next(p for p in self.market["plugins"] if p["name"] == "brand-system")
        self.assertEqual(entry["version"], self.plugin["version"])
        version = (self.fm.get("metadata") or {}).get("version")
        if version is not None:
            self.assertEqual(version, self.plugin["version"], "SKILL.md metadata.version and plugin.json differ")


if __name__ == "__main__":
    unittest.main()
