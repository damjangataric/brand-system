#!/usr/bin/env python3
"""Start a new, empty brand pack.

Usage:  python init_brand.py <pack_dir> --name "Vertigoat" [--goal basic|advanced|professional] [--slug vertigoat]
Creates brand.json, an empty tokens.json and an assets/ folder. Refuses to overwrite an existing brand.json.

Every brand has its own pack, in its own folder, with its own slug. The slug names the installed skill
(<slug>-brand), so two brands with one slug would replace each other. A folder inside another brand's pack
and a slug that a brand next to this one already uses are refused.
"""
import argparse
import datetime as dt
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from brandlib import read_json, write_json  # noqa: E402


# Letters that don't split into a plain letter and an accent. Cyrillic covers Serbian, Macedonian, Russian,
# Ukrainian and Bulgarian well enough for a file name.
LETTERS = dict(zip("đðøłßæœþıђѓєѕіїјљњћќўџґ",
                   "dj d o l ss ae oe th i dj g e z i i j lj nj c k u dz g".split()))
LETTERS.update(zip("абвгдежзийклмнопрстуфхцчшщъыьэюя",
                   "a b v g d e z z i i k l m n o p r s t u f h c c s s a y _ e ju ja".split()))


def slugify(name):
    """A short name for files and for the skill, or "" when the name has no letter this can write in a-z."""
    s = "".join(LETTERS.get(c, c) for c in unicodedata.normalize("NFC", name.lower())).replace("_", "")
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def pack_name(folder):
    """(name, slug) of the brand in this folder, or None. Drafts belong to their brand, so they don't count."""
    path = os.path.join(folder, "brand.json")
    if folder.endswith("-draft") or not os.path.exists(path):
        return None
    try:
        b = read_json(path)["brand"]
        return b["name"], b["slug"]
    except (ValueError, KeyError, TypeError):
        return None


def neighbours(root):
    """The other brands kept next to this folder."""
    parent = os.path.dirname(root)
    if not os.path.isdir(parent):
        return []
    found = (pack_name(os.path.join(parent, d)) for d in sorted(os.listdir(parent)) if os.path.join(parent, d) != root)
    return [f for f in found if f]


def enclosing(root):
    """The brand whose pack this folder sits in, if any."""
    folder = os.path.dirname(root)
    while folder != os.path.dirname(folder):
        found = pack_name(folder)
        if found:
            return found
        folder = os.path.dirname(folder)
    return None


def main():
    ap = argparse.ArgumentParser(description="Start a new brand pack")
    ap.add_argument("pack")
    ap.add_argument("--name", required=True)
    ap.add_argument("--goal", default="basic", choices=["basic", "advanced", "professional"])
    ap.add_argument("--slug", help="short name for files and for the skill, a-z, 0-9 and hyphens (default: made from the name)")
    a = ap.parse_args()
    root = os.path.abspath(a.pack)
    if os.path.exists(os.path.join(root, "brand.json")):
        there = pack_name(root)
        sys.exit(f"brand.json already exists in {root}; not overwriting"
                 + (f" {there[0]}. For another brand, use a folder of its own next to it." if there else ""))
    slug = a.slug or slugify(a.name)
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", slug):
        sys.exit(f"can't use {slug!r} as the short name" if slug else
                 f"can't make a short name in a-z from {a.name!r}. Ask the owner how to write it in Latin letters and pass it with --slug")
    inside = enclosing(root)
    if inside:
        sys.exit(f"{root} is inside the pack of {inside[0]}. Give each brand a folder of its own, next to the other one")
    others = neighbours(root)
    clash = next((n for n, s in others if s == slug), None)
    if clash:
        sys.exit(f"{clash} already uses the short name {slug!r}, so the two skills would replace each other. "
                 "Same brand? Work in its pack. Another brand? Pass a different --slug")
    os.makedirs(os.path.join(root, "assets"), exist_ok=True)
    today = dt.date.today().isoformat()
    write_json(os.path.join(root, "brand.json"), {
        "schemaVersion": "0.2",
        "brand": {"name": a.name, "slug": slug, "version": "0.1.0", "updated": today, "goalTier": a.goal},
        "tokens": {"base": "tokens.json", "themes": {"light": []}, "defaultTheme": "light"},
        "logo": {}, "typography": {"fonts": []}, "iconography": {}, "voice": {}, "layout": {}, "imagery": {}, "backgrounds": {}, "elements": {}, "examples": {},
        "sources": [],
        "history": [{"date": today, "text": "Brand pack started"}],
    })
    write_json(os.path.join(root, "tokens.json"), {})
    print(f"Created {root} (slug: {slug}, goal: {a.goal})")
    if others:
        print("Other brands in the same place, not touched: " + ", ".join(n for n, _ in others))


if __name__ == "__main__":
    main()
