#!/usr/bin/env python3
"""Build docs/demo/: one brand (Vertigoat) at four stages, plus index.html that plays them in a loop.

Open docs/demo/index.html in a browser (online, so the brand fonts load) and screen-record it for the README GIF.
Usage: python docs/demo/build_demo.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SCRIPTS = os.path.join(REPO, "brand-system", "scripts")
EXAMPLE = os.path.join(REPO, "examples", "vertigoat")


def run(*args):
    subprocess.run([sys.executable, *args], check=True, capture_output=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})


def load(p):
    with open(os.path.join(p, "brand.json"), encoding="utf-8") as f:
        return json.load(f)


def save(p, m):
    with open(os.path.join(p, "brand.json"), "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2, ensure_ascii=False)


def tokens(p, keep):
    path = os.path.join(p, "tokens.json")
    with open(path, encoding="utf-8") as f:
        t = json.load(f)
    t = {k: v for k, v in t.items() if k in keep}
    if "color" in t and "color" in keep and keep["color"]:
        t["color"] = {k: v for k, v in t["color"].items() if k in keep["color"]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(t, f, indent=2)


def render(pack, name):
    run(os.path.join(SCRIPTS, "render_dashboard.py"), pack, "-o", os.path.join(HERE, name))


def main():
    work = tempfile.mkdtemp()

    # 1 · Empty: just started
    s1 = os.path.join(work, "s1")
    run(os.path.join(SCRIPTS, "init_brand.py"), s1, "--name", "Vertigoat", "--goal", "professional")
    render(s1, "stage-1.html")

    # 2 · Basic: logo, brand colours and fonts confirmed; roles, dark theme and type scale waiting in a draft
    s2 = os.path.join(work, "vertigoat")
    shutil.copytree(EXAMPLE, s2, ignore=shutil.ignore_patterns("dashboard.html", "state.json"))
    m = load(s2)
    m["logo"] = {"variants": [v for v in m["logo"]["variants"] if v["id"] == "horizontal-full"]}
    for k in ("iconography", "voice", "layout", "imagery", "backgrounds", "elements", "examples"):
        m[k] = {}
    m["tokens"]["themes"] = {"light": []}
    m["typography"] = {"fonts": m["typography"]["fonts"]}
    m["history"] = [{"date": "2026-12-01", "text": "Brand pack started"},
                    {"date": "2026-12-01", "text": "Logo, brand colours and fonts captured from the brand book"}]
    save(s2, m)
    full_tokens = json.load(open(os.path.join(EXAMPLE, "tokens.json"), encoding="utf-8"))
    tokens(s2, {"color": {"brand": 1}, "font": 1})
    # the draft: everything the full example has beyond Basic, waiting for a yes
    d2 = os.path.join(work, "vertigoat-draft")
    shutil.copytree(EXAMPLE, d2, ignore=shutil.ignore_patterns("dashboard.html", "state.json"))
    dm = load(d2)
    dm["draft"] = {"of": "../vertigoat", "started": "2026-12-11"}
    for k in ("iconography", "voice", "imagery", "backgrounds", "elements", "examples"):
        dm[k] = {}
    dm["logo"] = {"variants": [v for v in dm["logo"]["variants"] if v["id"] == "horizontal-full"]}
    save(d2, dm)
    m["pendingDraft"] = {"path": "../vertigoat-draft", "started": "2026-12-11"}
    save(s2, m)
    render(s2, "stage-2.html")

    # 3 · Advanced: the draft accepted (roles, dark theme, type scale, spacing)
    s3 = os.path.join(work, "s3")
    shutil.copytree(d2, s3)
    m3 = load(s3)
    m3.pop("draft", None)
    m3["history"] = m["history"] + [{"date": "2026-12-12", "text": "Accepted proposals: colour, typography, layout"}]
    save(s3, m3)
    render(s3, "stage-3.html")

    # 4 · Professional: the full example (logo variations, favicon, backgrounds, voice, icons, imagery, elements, examples)
    render(EXAMPLE, "stage-4.html")
    shutil.rmtree(work)
    print("wrote stage-1..4.html; open index.html")


if __name__ == "__main__":
    main()
