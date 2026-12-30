"""Shared helpers for the tests: paths, running scripts, a throwaway copy of the example brand."""
import os
import shutil
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(REPO, "brand-system")
SCRIPTS = os.path.join(SKILL, "scripts")
EXAMPLE = os.path.join(REPO, "examples", "vertigoat")

sys.path.insert(0, SCRIPTS)


def run(script, *args, env=None):
    """Run a skill script the way the skill does; return the finished process."""
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *map(str, args)],
                          capture_output=True, text=True, timeout=300, env={**os.environ, **(env or {})})


def copy_example(test):
    """A writable copy of the example brand, removed when the test ends."""
    tmp = tempfile.mkdtemp(prefix="brand-system-test-")
    test.addCleanup(shutil.rmtree, tmp, True)
    dest = os.path.join(tmp, "vertigoat")
    shutil.copytree(EXAMPLE, dest)
    return dest


def has(module):
    try:
        __import__(module)
        return True
    except ImportError:
        return False
