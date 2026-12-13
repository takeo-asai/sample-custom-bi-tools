"""グラフ（class に chart を持つ要素）に role="img" と日本語の aria-label があることを確認する。

グラフは画像として読み上げられる。説明は日本語で書く。
使い方: python scripts/checks/chart-aria.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

JAPANESE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        attributes = {name: value or "" for name, value in attrs}
        if "chart" not in attributes.get("class", "").split():
            return
        if attributes.get("role") != "img":
            self.problem('グラフに role="img" がない')
        if not JAPANESE.search(attributes.get("aria-label", "")):
            self.problem("グラフに日本語の aria-label がない")


def main(paths):
    problems = []
    for path in paths:
        check = Check(path)
        check.feed(Path(path).read_text(encoding="utf-8"))
        check.close()
        problems += check.problems
    if problems:
        print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
