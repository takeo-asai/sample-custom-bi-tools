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
HOLD = 2  # seconds the result stays on screen at the end of a step

# Hashes what each chart is told to draw (its data, colors and labels), not the pixels:
# the pixels of the axis text differ a little from run to run even when nothing changed.
CHART_FINGERPRINTS = """
async () => {
  const echarts = await import("/vendor/echarts/echarts.esm.min.mjs");
  const out = {};
  for (const element of document.querySelectorAll(".chart")) {
    const chart = echarts.getInstanceByDom(element);
    if (!chart) continue;
    const data = new TextEncoder().encode(JSON.stringify(chart.getOption() ?? null));
    const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
    out[element.id] = [...hash.slice(0, 6)].map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  return out;
}
"""

# The charts' pixels. Only used to know when the drawing has stopped moving.
CHART_PIXELS = """
async () => {
  const out = [];
  for (const canvas of document.querySelectorAll(".chart canvas")) {
    const data = new TextEncoder().encode(canvas.toDataURL());
    out.push([...new Uint8Array(await crypto.subtle.digest("SHA-256", data)).slice(0, 4)].join(""));
  }
  return out;
}
"""

# The same charts' settings as text, so that the report can say what changed.
CHART_OPTIONS = """
async () => {
  const echarts = await import("/vendor/echarts/echarts.esm.min.mjs");
  const out = {};
  for (const element of document.querySelectorAll(".chart")) {
    const chart = echarts.getInstanceByDom(element);
    if (chart) out[element.id] = JSON.stringify(chart.getOption() ?? null);
  }
  return out;
}
"""

# The heading of the card each chart sits in, to name the chart in the report.
CHART_NAMES = """
() => Object.fromEntries(
  [...document.querySelectorAll(".chart")].map((element) => [
    element.id,
    element.closest("section")?.querySelector("h2, h3")?.textContent.trim() ?? element.id,
  ])
)
"""

# Drawn on top of the page (the video only): the pointer, a ripple on a click, a frame around
# the target and a caption, so that a viewer sees where and what the user operated.
# Styles are set through CSSOM, which the CSP allows.
OVERLAY = """
(() => {
  const css = (element, rules) => Object.assign(element.style, rules);
  const layer = (rules) => {
    const element = document.createElement("div");
    element.dataset.e2e = "";  // lets the screenshot hide what is drawn for the video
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
    hide(hidden) {
      for (const element of document.querySelectorAll("[data-e2e]")) {
        element.style.visibility = hidden ? "hidden" : "visible";
      }
    },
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

    def __init__(self, page, base_url, started, name):
        self.page = page
        self.name = name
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
            now = (
                self.page.evaluate(CHART_FINGERPRINTS),
                self.page.evaluate(CHART_PIXELS),
            )
            if now == last:
                return now[0]
            last = now
            self.page.wait_for_timeout(200)
        return last[0]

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
        options = {
            name: json.loads(text)
            for name, text in self.page.evaluate(CHART_OPTIONS).items()
        }
        # The whole page as the user sees it, without what is drawn on top for the video.
        self.page.evaluate("__e2e.hide(true)")
        picture = self.page.screenshot(full_page=True, animations="disabled")
        self.page.evaluate("__e2e.hide(false)")
        file = f"pictures/{self.name}-{len(self.steps)}.png"
        (OUT / file).parent.mkdir(parents=True, exist_ok=True)
        (OUT / file).write_bytes(picture)
        now = time.monotonic() - self.started
        text = [
            line for line in self.page.inner_text("main").splitlines() if line.strip()
        ]
        # Hold the result on screen, so that a viewer can see it before the clip ends.
        self.page.wait_for_timeout(HOLD * 1000)
        step = {
            "label": label,
            "text": text,
            "charts": charts,
            "options": options,
            "chart_names": self.page.evaluate(CHART_NAMES),
            "picture": hashlib.sha256(picture).hexdigest()[:12],
            "picture_file": file,
            "start": round(self.last, 2),
            "end": round(now + HOLD, 2),
        }
        self.last = time.monotonic() - self.started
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
    screen = Screen(context.new_page(), server, time.monotonic(), name)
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
