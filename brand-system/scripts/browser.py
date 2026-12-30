"""Use a Chromium that is already on the machine, through its debugging pipe. Nothing is installed, and pages can't reach the internet."""
import base64
import glob
import json
import os
import pathlib
import re
import select
import shutil
import signal
import subprocess
import tempfile
import time

NAMES = ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "chrome")
BROKEN = set()   # browsers that are installed but didn't start in this run, for example because the system blocks their sandbox


def candidates():
    """Every Chromium or Chrome on the machine. BRAND_SYSTEM_BROWSER names the only one to use; "none" switches this off."""
    chosen = os.environ.get("BRAND_SYSTEM_BROWSER")
    if chosen:
        return [] if chosen == "none" else [chosen]
    out = [shutil.which(n) for n in NAMES]
    roots = [os.environ.get("PLAYWRIGHT_BROWSERS_PATH"), "/opt/pw-browsers", "~/.cache/ms-playwright", "~/Library/Caches/ms-playwright"]
    for root in (os.path.expanduser(r) for r in roots if r and r != "0"):
        for pattern in ("chromium", "chromium-*/chrome-linux*/chrome", "chromium_headless_shell-*/chrome-*/*headless*shell",
                        "chromium-*/chrome-mac*/*.app/Contents/MacOS/*"):
            out += [h for h in sorted(glob.glob(os.path.join(root, pattern)), reverse=True) if os.path.isfile(h) and os.access(h, os.X_OK)][:1]
    app = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    out += [app] if os.path.exists(app) else []
    seen = {}
    for exe in filter(None, out):   # one program can be found under several names
        seen.setdefault(os.path.realpath(exe), exe)
    return [e for e in seen.values() if e not in BROKEN]


def find():
    """Path of the browser to use, or None."""
    return next(iter(candidates()), None)


class Page:
    """One local page in a browser without a window, at an exact size. Raises OSError if there is no browser or it fails.

        with Page("post.html", 1080, 1080) as page:
            page.evaluate("document.title")
            page.screenshot("post.png")
    """

    def __init__(self, html_path, width, height, scale=1, transparent=False, timeout=45):
        self.path, self.size, self.scale, self.transparent = html_path, (int(width), int(height)), scale, transparent
        self.timeout = timeout

    def __enter__(self):
        failed = OSError("no Chromium or Chrome found")
        for exe in candidates() if os.name == "posix" else []:
            try:
                self.start(exe)
                break
            except OSError as e:
                failed = e
                BROKEN.add(exe)
        else:
            raise failed
        try:
            self.open()
        except BaseException:
            self.close()
            raise
        return self

    def start(self, exe):
        self.count, self.buffer, self.events = 0, b"", []
        self.profile = tempfile.mkdtemp(prefix="brand-browser-")
        to_child, self.out = os.pipe()
        self.inp, from_child = os.pipe()
        args = [exe, "--headless", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--mute-audio", f"--user-data-dir={self.profile}",
                "--host-resolver-rules=MAP * ~NOTFOUND", "--remote-debugging-pipe", "about:blank"]
        if os.geteuid() == 0:   # Chromium refuses to start for root with its sandbox on
            args.insert(1, "--no-sandbox")
        # Chromium reads commands from file 3 and answers on file 4. The shell puts our two pipes there.
        self.proc = subprocess.Popen(["/bin/sh", "-c", f'exec "$@" 3<&{to_child} 4>&{from_child}', "sh", *args], pass_fds=(to_child, from_child),
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        os.close(to_child)
        os.close(from_child)
        self.session = None
        self.deadline = time.time() + self.timeout
        try:
            target = next(t for t in self.send("Target.getTargets")["targetInfos"] if t["type"] == "page")
            self.session = self.send("Target.attachToTarget", targetId=target["targetId"], flatten=True)["sessionId"]
        except BaseException:
            self.close()
            raise

    def open(self):
        self.send("Emulation.setDeviceMetricsOverride", width=self.size[0], height=self.size[1], deviceScaleFactor=self.scale, mobile=False)
        if self.transparent:
            self.send("Emulation.setDefaultBackgroundColorOverride", color={"r": 0, "g": 0, "b": 0, "a": 0})
        self.send("Page.enable")
        self.send("Page.navigate", url=pathlib.Path(self.path).resolve().as_uri())
        while "Page.loadEventFired" not in self.events:
            self.read()
        self.evaluate("document.fonts.ready.then(() => new Promise(r => setTimeout(r, 150)))")

    def __exit__(self, *exc):
        self.close()

    def close(self):
        for fd in (self.out, self.inp):
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            os.killpg(self.proc.pid, signal.SIGKILL)   # only the group started above
        except OSError:
            pass
        self.proc.wait()
        shutil.rmtree(self.profile, ignore_errors=True)

    def read(self):
        """Next message from the browser."""
        while b"\0" not in self.buffer:
            left = self.deadline - time.time()
            if left <= 0 or not select.select([self.inp], [], [], left)[0]:
                raise OSError("the browser took too long")
            data = os.read(self.inp, 1 << 20)
            if not data:
                raise OSError("the browser stopped")
            self.buffer += data
        raw, self.buffer = self.buffer.split(b"\0", 1)
        msg = json.loads(raw)
        if "method" in msg:
            self.events.append(msg["method"])
        return msg

    def send(self, method, **params):
        self.count += 1
        msg = {"id": self.count, "method": method, "params": params}
        if self.session:
            msg["sessionId"] = self.session
        data = json.dumps(msg).encode("utf-8") + b"\0"
        while data:
            data = data[os.write(self.out, data):]
        while True:
            got = self.read()
            if got.get("id") == self.count:
                if "error" in got:
                    raise OSError(got["error"].get("message", "browser error"))
                return got["result"]

    def evaluate(self, script):
        got = self.send("Runtime.evaluate", expression=script, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in got:
            raise OSError("script error: " + str(got["exceptionDetails"].get("exception", {}).get("description")))
        return got["result"].get("value")

    def screenshot(self, out_png):
        with open(out_png, "wb") as fh:
            fh.write(base64.b64decode(self.send("Page.captureScreenshot", format="png")["data"]))


def draw_svg(svg_text, out_png, width, height=None):
    """SVG text -> PNG. Returns "chromium", or None if there is no browser."""
    box = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', svg_text)
    height = height or (max(1, round(width * float(box.group(2)) / float(box.group(1)))) if box else width)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "x.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg_text)
        html = os.path.join(tmp, "x.html")
        with open(html, "w", encoding="utf-8") as fh:   # as an image, so a script inside the SVG can't run
            fh.write(f'<!DOCTYPE html><style>*{{margin:0}}</style><img src="x.svg" style="display:block;width:{width}px;height:{height}px">')
        try:
            with Page(html, width, height, transparent=True) as page:
                page.screenshot(out_png)
            return "chromium"
        except OSError:
            return None
