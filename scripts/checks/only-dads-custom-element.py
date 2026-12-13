"""Custom Element が DADS のもの（dads-*）だけであることを確認する。

ECharts を包む要素などは作らない。名前にハイフンを含む SVG の要素は Custom Element ではないので除く。
使い方: python scripts/checks/only-dads-custom-element.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import sys
from html.parser import HTMLParser
from pathlib import Path

SVG_TAGS = {
    "annotation-xml",
    "color-profile",
    "font-face",
    "font-face-format",
    "font-face-name",
    "font-face-src",
    "font-face-uri",
    "missing-glyph",
}


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        if "-" in tag and not tag.startswith("dads-") and tag not in SVG_TAGS:
            self.problem(
                f"<{tag}> は DADS の Custom Element ではない（dads-* だけ使える）"
            )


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
