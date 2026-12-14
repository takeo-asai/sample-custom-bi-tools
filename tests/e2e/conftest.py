"""E2E test support: the server, the browser screen, and the record that the report reads.

The app under test is the one in E2E_ROOT (default: this checkout). scripts/e2e.py runs the same
tests twice, against a base ref (before) and the working tree (after), and compares the records.
"""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(os.environ.get("E2E_ROOT", Path(__file__).resolve().parents[2]))
OUT = Path(os.environ.get("E2E_OUT", "e2e-report/after")).resolve()

# Reads the chart canvases: the same drawing gives the same fingerprint, so a change shows.
CHART_FINGERPRINTS = """
async () => {
  const out = {};
  for (const element of document.querySelectorAll(".chart")) {
    const canvas = element.querySelector("canvas");
    if (!canvas) continue;
    const data = new TextEncoder().encode(canvas.toDataURL());
    const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
    out[element.id] = [...hash.slice(0, 6)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  return out;
}
"""

# Drawn on top of the page (the video only): the pointer, a ripple on a click, a frame around
# the target and a caption, so that a viewer sees where and what the user operated.
# Styles are set through CSSOM, which the CSP allows.
OVERLAY = """
(() => {
  const css = (element, rules) => Object.assign(element.style, rules);
  const layer = (rules) => {
    const element = document.createElement("div");
    css(element, { position: "fixed", zIndex: 2147483647, pointerEvents: "none", ...rules });
    document.documentElement.append(element);
    return element;
  };
  const RED = "#e53935";
  let dot = null;
  const move = (x, y) => {
    dot ??= layer({ width: "18px", height: "18px", borderRadius: "50%", background: RED + "cc", border: "2px solid #fff", boxShadow: "0 0 6px #0008" });
    css(dot, { left: x - 9 + "px", top: y - 9 + "px" });
  };
  const ripple = (x, y) => {
    const wave = layer({ left: x - 30 + "px", top: y - 30 + "px", width: "60px", height: "60px", borderRadius: "50%", border: "4px solid " + RED });
    wave.animate([{ transform: "scale(0.2)", opacity: 1 }, { transform: "scale(1.3)", opacity: 0 }], { duration: 700 }).onfinish = () => wave.remove();
  };
  document.addEventListener("mousemove", (event) => move(event.clientX, event.clientY), true);
  document.addEventListener("mousedown", (event) => ripple(event.clientX, event.clientY), true);
  let caption = null;
  window.__e2e = {
    ripple,
    mark(rect) {
      const frame = layer({ left: rect.x - 4 + "px", top: rect.y - 4 + "px", width: rect.width + 8 + "px", height: rect.height + 8 + "px", border: "3px solid " + RED, borderRadius: "6px" });
      frame.animate([{ opacity: 1 }, { opacity: 1, offset: 0.7 }, { opacity: 0 }], { duration: 2200 }).onfinish = () => frame.remove();
    },
    note(text) {
      caption?.remove();
      caption = layer({ left: "50%", bottom: "24px", transform: "translateX(-50%)", padding: "8px 20px", borderRadius: "8px", background: "#000000d9", color: "#fff", font: "700 20px sans-serif" });
      caption.textContent = text;
    },
  };
})();
"""


@pytest.fixture(scope="session")
def server():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    process = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(port)],
        cwd=ROOT,
        env={**os.environ, "AUTH_DISABLED": "1"},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    url = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            urllib.request.urlopen(f"{url}/api/dashboards", timeout=1).close()
            break
        except OSError:
            time.sleep(0.2)
    else:
        process.kill()
        raise RuntimeError("the app did not start")
    yield url
    process.terminate()
    process.wait()


class Screen:
    """A browser page that records what the user sees, step by step, for the report."""

    def __init__(self, page, base_url, started):
        self.page = page
        self.base_url = base_url
        self.started = (
            started  # when the video started; a step is a time span of the video
        )
        self.last = 0.0
        self.steps = []
        self.problems = []
        page.on("console", self._console)
        page.on("pageerror", lambda error: self.problems.append(f"error: {error}"))
        page.on("response", self._response)

    def _console(self, message):
        if message.type == "error":
            self.problems.append(f"console: {message.text}")

    def _response(self, response):
        if response.status >= 400:
            self.problems.append(f"{response.status}: {response.url}")

    def open(self, path):
        self.page.goto(f"{self.base_url}{path}")
        return self.settle()

    def settle(self):
        """Wait until the drawing stops changing, and return the chart fingerprints."""
        self.page.wait_for_load_state("networkidle")
        last = None
        for _ in range(50):
            now = self.page.evaluate(CHART_FINGERPRINTS)
            if now == last:
                return now
            last = now
            self.page.wait_for_timeout(200)
        return last

    def _point(self, target, note):
        """Glide the pointer to the target, frame it and say what is done."""
        target.scroll_into_view_if_needed()
        box = target.bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.page.evaluate(
            "([box, note]) => { __e2e.mark(box); __e2e.note(note); }", [box, note]
        )
        self.page.mouse.move(x, y, steps=25)
        self.page.wait_for_timeout(500)
        return x, y

    def click(self, target, note):
        """Click, showing the pointer, a ripple and the note in the video."""
        self._point(target, note)
        target.click()

    def choose(self, selector, value, note):
        """Choose an option of a select, showing where and what in the video."""
        x, y = self._point(self.page.locator(selector), note)
        self.page.evaluate("([x, y]) => __e2e.ripple(x, y)", [x, y])
        self.page.select_option(selector, value)

    def fill(self, target, value, note):
        """Type into a field and leave it, showing where and what in the video."""
        x, y = self._point(target, note)
        self.page.evaluate("([x, y]) => __e2e.ripple(x, y)", [x, y])
        target.fill(value)
        target.press("Tab")

    def note(self, text):
        self.page.evaluate("(text) => __e2e.note(text)", text)

    def snap(self, label):
        """Record the visible text and the charts at this point. Returns the record."""
        charts = self.settle()
        now = time.monotonic() - self.started
        text = [
            line for line in self.page.inner_text("main").splitlines() if line.strip()
        ]
        # The step is the span of the video since the last one, plus a moment to see the result.
        step = {
            "label": label,
            "text": text,
            "charts": charts,
            "start": round(self.last, 2),
            "end": round(now + 0.8, 2),
        }
        self.last = now
        self.steps.append(step)
        return step


@pytest.fixture
def screen(browser, server, request):
    name = hashlib.sha1(request.node.nodeid.encode()).hexdigest()[:10]
    context = browser.new_context(
        viewport={"width": 1280, "height": 720},
        locale="ja-JP",
        record_video_dir=OUT / "videos",
        record_video_size={"width": 960, "height": 540},
    )
    context.add_init_script(OVERLAY)
    screen = Screen(context.new_page(), server, time.monotonic())
    yield screen
    video = screen.page.video
    context.close()
    target = OUT / "videos" / f"{name}.webm"
    shutil.move(video.path(), target)
    request.node.e2e = {
        "id": request.node.nodeid,
        "title": (request.node.function.__doc__ or request.node.name).strip(),
        "video": f"videos/{name}.webm",
        "duration": round(time.monotonic() - screen.started, 2),
        "steps": screen.steps,
    }
    # Every screen must run without errors: no console error, no CSP violation, no failed request.
    assert not screen.problems, screen.problems


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.outcome != "passed" or call.when == "call":
        outcomes = item.__dict__.setdefault("e2e_outcomes", {})
        outcomes[call.when] = report.outcome
    return report


def pytest_sessionfinish(session):
    records = []
    for item in session.items:
        record = getattr(item, "e2e", None)
        if record is None:
            continue
        failed = "failed" in item.__dict__.get("e2e_outcomes", {}).values()
        records.append({**record, "outcome": "failed" if failed else "passed"})
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "results.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=1), encoding="utf-8"
    )
