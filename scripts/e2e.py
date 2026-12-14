"""Run the E2E tests before (a base git ref) and after (the working tree), and build the report.

    mise run e2e                    # compare with main
    mise run e2e -- --base HEAD~1   # compare with another ref
    mise run e2e -- --headed        # other arguments go to pytest

The result is app/static/e2e-report/, which the app serves at /e2e-report/. The "before" run is cached by commit and by the tests.
"""

import argparse
import difflib
import hashlib
import html
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "e2e-report"  # work: the runs and the cache of before
SERVED = ROOT / "app/static/e2e-report"  # the report the app serves at /e2e-report/
VENDOR = Path("app/static/vendor")


def git(*args, cwd=ROOT):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout.strip()


def run_tests(app_root, out, pytest_args):
    """Run the tests (always the ones in this checkout) against the app in app_root."""
    shutil.rmtree(out, ignore_errors=True)
    env = {**os.environ, "E2E_ROOT": str(app_root), "E2E_OUT": str(out)}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "tests/e2e", *pytest_args],
        cwd=ROOT,
        env=env,
        check=False,
    ).returncode


def tests_digest():
    digest = hashlib.sha1()
    for path in sorted((ROOT / "tests/e2e").glob("*.py")):
        digest.update(path.read_bytes())
    return digest.hexdigest()[:8]


def run_before(base, pytest_args):
    sha = git("rev-parse", "--short", base)
    out = REPORT / "before" / f"{sha}-{tests_digest()}"
    if (out / "results.json").exists():
        print(f"before: {base} ({sha}) is cached")
        return sha, out
    worktree = Path(tempfile.mkdtemp(prefix="e2e-before-")) / "app"
    git("worktree", "add", "--detach", str(worktree), sha)
    try:
        shutil.copytree(
            ROOT / VENDOR, worktree / VENDOR
        )  # gitignored, so not in the checkout
        run_tests(worktree, out, pytest_args)
    finally:
        git("worktree", "remove", "--force", str(worktree))
    return sha, out


def load(out):
    path = out / "results.json"
    records = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return {record["id"]: record for record in records}


def compare_text(old, new):
    """The changed lines. Lines that changed one to one are paired as old -> new."""
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
        None, old, new, autojunk=False
    ).get_opcodes():
        if tag == "equal":
            continue
        if tag == "replace" and i2 - i1 == j2 - j1:
            out += [("change", old[i1 + k], new[j1 + k]) for k in range(i2 - i1)]
        else:
            out += [("remove", line, None) for line in old[i1:i2]]
            out += [("add", None, line) for line in new[j1:j2]]
    return out


def leaves(a, b, path=()):
    """Every place where two chart settings differ, as (path, old, new)."""
    if isinstance(a, dict) and isinstance(b, dict):
        for key in sorted(a.keys() | b.keys()):
            yield from leaves(a.get(key), b.get(key), (*path, key))
    elif isinstance(a, list) and isinstance(b, list):
        for i in range(max(len(a), len(b))):
            yield from leaves(
                a[i] if i < len(a) else None, b[i] if i < len(b) else None, (*path, i)
            )
    elif a != b:
        yield path, a, b


KEYS = {
    "data": "データ",
    "color": "色",
    "name": "名前",
    "text": "文字",
    "series": "系列",
}


def where(path):
    """A place in the chart settings, in words: ["series", 1, "data"] -> "2 番目の系列のデータ"."""
    parts = []
    for part in path:
        if isinstance(part, int):
            if parts and parts[-1] == "系列":
                parts[-1] = f"{part + 1} 番目の系列"
            else:
                parts[-1:] = [f"{parts[-1]}[{part}]"] if parts else [f"[{part}]"]
        else:
            parts.append(KEYS.get(part, part))
    return "の".join(parts)


def short(value):
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 40 else text[:39] + "…"


def compare_chart(old, new, limit=6):
    """What changed in one chart's settings, as short sentences."""
    groups = {}
    for path, a, b in leaves(old, new):
        # All the points under one "data" are counted together.
        cut = path.index("data") + 1 if "data" in path else len(path)
        groups.setdefault(path[:cut], []).append((path, a, b))
    notes = []
    for key, items in groups.items():
        _, a, b = items[0]
        if "data" in key:
            notes.append(
                f"{where(key)}: {len(items)} か所が変わった（例: {short(a)} → {short(b)}）"
            )
        else:
            notes.append(f"{where(key)}: {short(a)} → {short(b)}")
    if len(notes) > limit:
        notes = [*notes[:limit], f"ほか {len(notes) - limit} 件"]
    return notes


def compare_steps(before, after):
    """Per step: the lines that changed, and the charts whose settings changed."""
    steps = []
    before_steps = {step["label"]: step for step in before["steps"]} if before else {}
    for step in after["steps"]:
        old = before_steps.get(step["label"])
        lines, charts, looks = [], {}, False
        if old is not None:
            looks = step["picture"] != old["picture"]
            lines = compare_text(old["text"], step["text"])
            for name in step["charts"]:
                if step["charts"][name] != old["charts"].get(name):
                    title = step.get("chart_names", {}).get(name, name)
                    charts[title] = compare_chart(
                        old["options"].get(name), step["options"].get(name)
                    )
        steps.append(
            {
                "label": step["label"],
                "old": old,
                "new": step,
                "lines": lines,
                "charts": charts,
                "looks": looks,
            }
        )
    return steps


def changed(step):
    return step["old"] is None or step["lines"] or step["charts"] or step["looks"]


def verdict(before, after, steps):
    if after is None:
        return "removed", "確認をやめた"
    if after["outcome"] != "passed":
        return "bad", "期待どおりに動かない" if before and before[
            "outcome"
        ] == "passed" else "動かなかった"
    if before is None or before["outcome"] != "passed":
        return "new", "新しく確認した" if before is None else "直った"
    if any(changed(step) for step in steps):
        return "changed", "動くが、表示が変わった"
    return "same", "変わっていない"


def video(base, record, start=0, end=None):
    """A <video> for the span start..end of a recorded video; the file is copied next to the report."""
    if record is None:
        return "<p>（なし）</p>"
    side = "after" if base == REPORT / "after" else "before"
    name = f"{side}-{Path(record['video']).name}"
    (SERVED / "videos").mkdir(parents=True, exist_ok=True)
    shutil.copy(base / record["video"], SERVED / "videos" / name)
    end = record["duration"] if end is None else end
    return (
        f'<video muted playsinline preload="auto" data-src="/e2e-report/videos/{name}" '
        f'data-start="{start}" data-end="{end}"></video>'
    )


def stills(before_dir, step):
    """The page at the end of a step, before and after, and the places where they differ (drawn by report.js)."""
    names = {}
    for side, base, record in (
        ("before", before_dir, step["old"]),
        ("after", REPORT / "after", step["new"]),
    ):
        name = f"{side}-{Path(record['picture_file']).name}"
        (SERVED / "pictures").mkdir(parents=True, exist_ok=True)
        shutil.copy(base / record["picture_file"], SERVED / "pictures" / name)
        names[side] = f"/e2e-report/pictures/{name}"
    return f"""<div class="stills" data-before="{names["before"]}" data-after="{names["after"]}">
      <figure class="diff">{chip("違う場所（赤）", "red", "outlined")} <span class="count"></span>
        <canvas aria-label="変更前と変更後で違う場所を赤く示した画面"></canvas></figure>
      <div class="images">
        <figure>{chip("変更前", "gray", "outlined")}<img src="{names["before"]}" alt="変更前の画面"></figure>
        <figure>{chip("変更後", "gray", "outlined")}<img src="{names["after"]}" alt="変更後の画面"></figure>
      </div>
    </div>"""


OUTCOME = {"passed": "成功", "failed": "失敗"}

CHIP = {  # verdict -> chip-label color
    "same": "green",
    "changed": "yellow",
    "bad": "red",
    "new": "blue",
    "removed": "gray",
}
ICON = (
    '<svg class="dads-disclosure__icon" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">'
    '<circle cx="12" cy="12" r="11" fill="currentcolor" />'
    '<circle class="dads-disclosure__icon-circle" cx="12" cy="12" r="8" fill="currentcolor" />'
    '<path class="dads-disclosure__icon-triangle" d="M17 10H7L12 15L17 10Z" fill="Canvas" /></svg>'
)


def chip(text, color, style="filled-1"):
    return f'<span class="dads-chip-label" data-style="{style}" data-color="{color}">{html.escape(text)}</span>'


def heading(level, size, text):
    return (
        f'<div class="dads-heading" data-size="{size}"><h{level} class="dads-heading__heading">'
        f"{html.escape(text)}</h{level}></div>"
    )


def disclosure(summary, content, opened=False):
    return f"""<!-- component: disclosure -->
<details class="dads-disclosure"{" open" if opened else ""}>
  <summary class="dads-disclosure__summary">{ICON}{summary}</summary>
  <div class="dads-disclosure__content">{content}</div>
</details>"""


def pair(before_video, after_video):
    """Before and after side by side, played together with one button and one slider."""
    return f"""<div class="pair">
      <div class="videos">
        <figure>{chip("変更前", "gray", "outlined")}{before_video}</figure>
        <figure>{chip("変更後", "gray", "outlined")}{after_video}</figure>
      </div>
      <div class="controls">
        <!-- component: button -->
        <button class="dads-button" data-size="md" data-type="outline" type="button">▶ 同時に再生</button>
        <!-- DADS にスライダーはない。再生位置を合わせるために、標準の input を使う -->
        <input type="range" min="0" max="1" step="0.001" value="0" aria-label="再生位置">
      </div>
    </div>"""


def diff_html(step):
    if step["old"] is None:
        return "<p>変更前にない場面</p>"
    lines = ""
    if step["looks"]:
        lines += f"<p>{chip('変化', 'yellow', 'outlined')} 画面の見た目が変わった</p>"
    for kind, old, new in step["lines"]:
        if kind == "change":
            lines += f"<p>{chip('変化', 'yellow', 'outlined')} {html.escape(old)} → {html.escape(new)}</p>"
        elif kind == "add":
            lines += f"<p>{chip('追加', 'green', 'outlined')} {html.escape(new)}</p>"
        else:
            lines += f"<p>{chip('削除', 'red', 'outlined')} {html.escape(old)}</p>"
    charts = ""
    for name, notes in step["charts"].items():
        items = "".join(f"<li>{html.escape(note)}</li>" for note in notes)
        charts += (
            f"<p>{chip('変化', 'yellow', 'outlined')} グラフ {html.escape(name)}</p>"
            f"<ul>{items}</ul>"
        )
    return lines + charts or "<p>見た目も、文字も、グラフも変わらない</p>"


def scenario(after, before, before_dir, index):
    """The detail of one scenario, and what the list at the top shows."""
    steps = compare_steps(before, after) if after else []
    kind, label = verdict(before, after, steps)
    record = after or before
    # Only the steps that differ are shown as clips (all of them when the scenario fails).
    shown = [step for step in steps if kind == "bad" or changed(step)]
    rest = [step["label"] for step in steps if step not in shown]
    parts = ""
    for step in shown:
        before_video = (
            video(before_dir, before, step["old"]["start"], step["old"]["end"])
            if step["old"]
            else video(before_dir, None)
        )
        after_video = video(
            REPORT / "after", after, step["new"]["start"], step["new"]["end"]
        )
        parts += f"""
  <section class="step">
    {heading(3, 20, step["label"])}
    {diff_html(step)}
    {stills(before_dir, step) if step["looks"] else ""}
    {disclosure("動画で見る", pair(before_video, after_video))}
  </section>"""
    if rest:
        parts += f"<p>変化なし: {html.escape('、'.join(rest))}</p>"
    outcomes = f"変更前: {OUTCOME[before['outcome']] if before else 'なし'} / 変更後: {OUTCOME[after['outcome']] if after else 'なし'}"
    parts += disclosure(
        f"最初から最後までの動画（{outcomes}）",
        pair(video(before_dir, before), video(REPORT / "after", after)),
    )
    summary = f"{chip(label, CHIP[kind])} {html.escape(record['title'])}"
    detail = (
        f'<div id="s{index}">' + disclosure(summary, parts, kind != "same") + "</div>"
    )
    return {
        "kind": kind,
        "label": label,
        "title": record["title"],
        "changed": sum(1 for step in steps if changed(step)),
        "total": len(steps),
        "detail": detail,
    }


STYLE = """
.pair .videos { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
@media (min-width: 768px) { .pair .videos { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.pair figure { margin: 0; }
.pair video { display: block; width: 100%; margin-top: 0.5rem; }
.controls { display: flex; gap: 1rem; align-items: center; margin-top: 0.5rem; }
.controls input { flex: 1; }
.step { display: grid; gap: 0.75rem; margin: 1rem 0; }
.stills { display: grid; gap: 1rem; }
.stills figure { margin: 0; }
.stills img, .stills canvas { display: block; width: 100%; height: auto; margin-top: 0.5rem; border: 1px solid #ccc; }
.stills .images { display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
@media (min-width: 768px) { .stills .images { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.dads-disclosure + .dads-disclosure, #detail > div + div { margin-top: 0.5rem; }
"""


PLAYER = """
// A pair plays before and after together: both start at once, a finished one waits for the other,
// and then both start again. The slider moves both to the same point of their spans.
function setup(pair) {
  const videos = [...pair.querySelectorAll("video")];
  const button = pair.querySelector("button");
  const range = pair.querySelector("input");
  const span = (v) => [+v.dataset.start, +v.dataset.end];
  let playing = false;
  let restarting = false;

  const seek = (p) => videos.forEach((v) => {
    const [start, end] = span(v);
    v.currentTime = start + (end - start) * p;
  });
  const seeked = (v) => new Promise((done) => {
    v.addEventListener("seeked", done, { once: true });
    setTimeout(done, 500);
  });
  const restart = async () => {
    restarting = true;
    seek(0);
    await Promise.all(videos.map(seeked));
    await Promise.all(videos.map((v) => v.play()));
    restarting = false;
  };
  const tick = () => {
    if (!playing) return;
    if (!restarting) {
      const running = videos.filter((v) => v.currentTime < span(v)[1] && !v.ended);
      videos.filter((v) => !running.includes(v)).forEach((v) => v.pause());
      const lead = videos[videos.length - 1];
      const [start, end] = span(lead);
      range.value = Math.min(1, Math.max(0, (lead.currentTime - start) / (end - start)));
      if (running.length === 0) restart();
    }
    requestAnimationFrame(tick);
  };
  const play = () => { playing = true; button.textContent = "⏸ 停止"; restart(); tick(); };
  const stop = () => { playing = false; button.textContent = "▶ 同時に再生"; videos.forEach((v) => v.pause()); };

  videos.forEach((v) => { v.src = v.dataset.src; });
  button.addEventListener("click", () => (playing ? stop() : play()));
  range.addEventListener("input", () => { stop(); seek(+range.value); });
  // Start by itself when the pair comes into view, so that the difference is seen at once.
  new IntersectionObserver((entries, observer) => {
    if (entries.some((entry) => entry.isIntersecting)) { observer.disconnect(); play(); }
  }).observe(pair);
}
document.querySelectorAll(".pair").forEach(setup);

// The places where the two screens differ are painted red over a faded copy of the after screen.
const load = (src) => new Promise((done, fail) => {
  const image = new Image();
  image.onload = () => done(image);
  image.onerror = fail;
  image.src = src;
});
const pixels = (image, width, height) => {
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d", { willReadFrequently: true });
  context.drawImage(image, 0, 0);
  return context.getImageData(0, 0, width, height).data;
};
async function drawDifference(stills) {
  const [before, after] = await Promise.all([load(stills.dataset.before), load(stills.dataset.after)]);
  const width = Math.max(before.width, after.width);
  const height = Math.max(before.height, after.height);
  const a = pixels(before, width, height);
  const b = pixels(after, width, height);
  const canvas = stills.querySelector("canvas");
  canvas.width = width;
  canvas.height = height;
  const context = canvas.getContext("2d");
  const out = context.createImageData(width, height);
  const differs = new Uint8Array(width * height);
  let count = 0;
  for (let i = 0; i < width * height; i++) {
    const k = i * 4;
    const d = Math.abs(a[k] - b[k]) + Math.abs(a[k + 1] - b[k + 1]) + Math.abs(a[k + 2] - b[k + 2]) + Math.abs(a[k + 3] - b[k + 3]);
    if (d > 0) { differs[i] = 1; count++; }
    // The after screen, faded to 30%.
    for (let c = 0; c < 3; c++) out.data[k + c] = 255 - (255 - b[k + c]) * 0.3;
    out.data[k + 3] = 255;
  }
  // A difference of one pixel is hard to see: paint a 5 x 5 square around each.
  const R = 2;
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      if (!differs[y * width + x]) continue;
      for (let dy = -R; dy <= R; dy++) {
        for (let dx = -R; dx <= R; dx++) {
          const nx = x + dx, ny = y + dy;
          if (nx < 0 || ny < 0 || nx >= width || ny >= height) continue;
          const k = (ny * width + nx) * 4;
          out.data[k] = 229; out.data[k + 1] = 57; out.data[k + 2] = 53;
        }
      }
    }
  }
  context.putImageData(out, 0, 0);
  stills.querySelector(".count").textContent = `違う点: ${count.toLocaleString("ja-JP")}`;
}
document.querySelectorAll(".stills").forEach(drawDifference);
"""


COMPONENTS = [
    "breadcrumb",
    "button",
    "chip-label",
    "disclosure",
    "heading",
    "link",
    "table",
]


def build_report(base, sha, before_dir):
    # A branch or tag is shown with its commit; a commit is shown as the commit only.
    label = sha if base.startswith(sha) else f"{base}、{sha}"
    shutil.rmtree(SERVED, ignore_errors=True)
    SERVED.mkdir(parents=True)
    before, after = load(before_dir), load(REPORT / "after")
    ids = list(after) + [id_ for id_ in before if id_ not in after]
    items = [
        scenario(after.get(id_), before.get(id_), before_dir, index)
        for index, id_ in enumerate(ids)
    ]

    counts = "".join(
        f"{chip(f'{label} {n} 件', CHIP[kind])}"
        for kind in CHIP
        for label, n in [
            (
                next((i["label"] for i in items if i["kind"] == kind), ""),
                sum(i["kind"] == kind for i in items),
            )
        ]
        if n
    )
    rows = "".join(
        f'<tr><td><a class="dads-link" href="#s{index}">{html.escape(item["title"])}</a></td>'
        f"<td>{chip(item['label'], CHIP[item['kind']])}</td>"
        f"<td>{item['changed']} / {item['total']}</td></tr>"
        for index, item in enumerate(items)
    )
    styles = "".join(
        f'<link rel="stylesheet" href="/vendor/dads/components/{name}/{name}.css">\n'
        for name in COMPONENTS
    )
    # The app's CSP allows no inline script or style: the CSS and the JS are files.
    page = f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>動作確認の結果</title>
<link rel="stylesheet" href="/vendor/fonts/noto-sans-jp/400.css">
<link rel="stylesheet" href="/vendor/fonts/noto-sans-jp/700.css">
<link rel="stylesheet" href="/vendor/dads/global.css">
{styles}<link rel="stylesheet" href="/css/app.css">
<link rel="stylesheet" href="/e2e-report/report.css">
<script defer src="/e2e-report/report.js"></script></head><body>
<main>
  <!-- component: breadcrumb -->
  <nav class="dads-breadcrumb" aria-labelledby="breadcrumb-label">
    <span id="breadcrumb-label" class="dads-u-visually-hidden">現在位置</span>
    <p class="dads-breadcrumb__list">
      <span class="dads-breadcrumb__item">
        <a class="dads-breadcrumb__link" href="/">ダッシュボード一覧</a>
        <span class="dads-breadcrumb__separator">
          <svg class="dads-breadcrumb__separator-icon" width="12" height="12" viewBox="0 0 12 12" aria-hidden="true">
            <path d="M4.5 11L4 10.5L8 6.5L4 2.5L4.5 2L9 6.5L4.5 11Z" fill="currentcolor" />
          </svg>
        </span>
      </span>
      <span class="dads-breadcrumb__item" aria-current="page">動作確認</span>
    </p>
  </nav>

  <!-- component: heading -->
  <div class="dads-heading" data-size="36" data-rule="6"><h1 class="dads-heading__heading">動作確認の結果</h1></div>
  <p>変更前（{html.escape(label)}）と変更後で、同じ操作をして、画面を比べました。違いを、シナリオごとに示します。</p>

  <section aria-labelledby="summary-heading">
    {heading(2, 24, "結果の一覧").replace("<h2 ", '<h2 id="summary-heading" ')}
    <div class="chips">{counts}</div>
    <!-- component: table -->
    <div class="dads-table table-full">
      <table class="dads-table__table">
        <thead><tr>
          <th class="dads-table__col-header" scope="col">シナリオ</th>
          <th class="dads-table__col-header" scope="col">結果</th>
          <th class="dads-table__col-header" scope="col">変わった場面</th>
        </tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </section>

  <section id="detail" aria-labelledby="detail-heading">
    {heading(2, 24, "シナリオごとの比較").replace("<h2 ", '<h2 id="detail-heading" ')}
    {"".join(item["detail"] for item in items)}
  </section>
</main>
</body></html>"""
    (SERVED / "index.html").write_text(page, encoding="utf-8")
    (SERVED / "report.css").write_text(STYLE, encoding="utf-8")
    (SERVED / "report.js").write_text(PLAYER, encoding="utf-8")
    return "http://localhost:8000/e2e-report/ (mise run dev)"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--base", default="main", help="the git ref for before (default: main)"
    )
    args, pytest_args = parser.parse_known_args()
    sha, before_dir = run_before(args.base, pytest_args)
    code = run_tests(ROOT, REPORT / "after", pytest_args)
    print(f"report: {build_report(args.base, sha, before_dir)}")
    # The report is built even when the tests fail; the exit code is the result of the "after" run.
    sys.exit(code)


if __name__ == "__main__":
    main()
