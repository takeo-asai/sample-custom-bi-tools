"""style 属性がないことを確認する。

スタイルは app.css に書く。style 属性は、DADS の日付ピッカーのポップオーバー（data-js-calendar-popover、
最初に閉じておく display: none）だけ許す。CSP は style-src-attr 'unsafe-inline' でこれを通す。
使い方: python scripts/checks/no-style-attribute.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import sys
from html.parser import HTMLParser
from pathlib import Path


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        names = {name for name, _ in attrs}
        if "style" in names and "data-js-calendar-popover" not in names:
            self.problem(f"<{tag}> に style 属性がある。app.css に書く")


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
