"""src のない <script>（インラインのスクリプト）がないことを確認する。

CSP の script-src 'self' で、インラインのスクリプトは動かない。JS ファイルに書く。
type が JS でない <script>（JSON などのデータブロック）は対象外。
使い方: python scripts/checks/no-inline-script.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import sys
from html.parser import HTMLParser
from pathlib import Path

JS_TYPES = {"", "module", "text/javascript", "application/javascript"}


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag != "script" or "src" in attributes:
            return
        if (attributes.get("type") or "").lower() in JS_TYPES:
            self.problem("src のない <script> がある。JS ファイルに書く")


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
