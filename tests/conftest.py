"""Browser tests: render decks with Quarto and drive them with Playwright."""

import base64
import functools
import re
import shutil
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = Path(__file__).resolve().parent / "fixtures"

expect.set_options(timeout=10_000)

# red-blue.gif: 40x40, a red frame then a blue frame, 300 ms each, looping
FRAME_MS = 300


class Site:
    """A folder of rendered decks, served over HTTP."""

    def __init__(self, root, url):
        self.root = root
        self.url = url
        self.cache = {}

    def render(self, name, body, options=""):
        """Render a deck once per name and return its URL.

        `options` is extra YAML for the header.
        """
        if name in self.cache:
            return self.cache[name]
        folder = self.root / name
        folder.mkdir(exist_ok=True)
        shutil.copytree(ROOT / "_extensions" / "gif-control", folder / "_extensions" / "gif-control", dirs_exist_ok=True)
        shutil.copytree(FIXTURES, folder / "fixtures", dirs_exist_ok=True)
        header = ["---", "title: Test", "format: revealjs", "revealjs-plugins: [gif-control]"]
        header += options.strip().splitlines()
        header.append("---")
        (folder / "deck.qmd").write_text("\n".join(header) + "\n" + body, encoding="utf-8")

        result = subprocess.run(
            [shutil.which("quarto"), "render", "deck.qmd"],
            cwd=folder,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode:
            pytest.fail(result.stderr)
        url = self.url + name + "/deck.html"
        self.cache[name] = url
        return url


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    root = tmp_path_factory.mktemp("site")
    handler = functools.partial(QuietHandler, directory=str(root))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield Site(root, f"http://127.0.0.1:{server.server_port}/")
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        yield browser
        browser.close()


# The colour of the frame an <img> is showing, read from a screenshot
COLOUR_JS = """async (base64) => {
  const bytes = Uint8Array.from(atob(base64), (c) => c.charCodeAt(0));
  const bitmap = await createImageBitmap(new Blob([bytes], {type: "image/png"}));
  const canvas = new OffscreenCanvas(1, 1);
  const context = canvas.getContext("2d");
  context.drawImage(bitmap, bitmap.width / 2, bitmap.height / 2, 1, 1, 0, 0, 1, 1);
  const [r, g, b] = context.getImageData(0, 0, 1, 1).data;
  return r > 200 && b < 80 ? "red" : b > 200 && r < 80 ? "blue" : `rgb(${r},${g},${b})`;
}"""


class Deck:
    """One open deck."""

    def __init__(self, page):
        self.page = page

    def open(self, url):
        self.page.goto(url)
        self.page.wait_for_function("window.Reveal && window.Reveal.isReady()")

    def go(self, h, f=None):
        self.page.evaluate("([h, f]) => Reveal.slide(h, 0, f)", [h, f])

    def colour(self, selector):
        shot = self.page.locator(selector).screenshot(animations="allow")
        return self.page.evaluate(COLOUR_JS, base64.b64encode(shot).decode())

    def colours(self, selector, seconds):
        """The frames shown over `seconds`, with repeats collapsed: e.g. ['red', 'blue']."""
        seen = []
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            colour = self.colour(selector)
            if not seen or seen[-1] != colour:
                seen.append(colour)
            time.sleep(0.03)
        return seen

    def wait_until_controlled(self, selector):
        """Wait until the plugin has given the image its blob: copy."""
        expect(self.page.locator(selector)).to_have_attribute("src", re.compile("^blob:"))

    def src(self, selector):
        return self.page.locator(selector).get_attribute("src")


@pytest.fixture
def deck(browser):
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    yield Deck(page)
    context.close()
    assert not errors, errors
