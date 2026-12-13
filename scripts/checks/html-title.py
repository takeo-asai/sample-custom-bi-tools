"""<title> があり、空でないことを確認する。

ダッシュボード一覧が、各画面の <title> を一覧の名前に使う。
使い方: python scripts/checks/html-title.py ファイル...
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
        self.in_title = False
        self.title = ""

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.title += data

    def finish(self):
        if not self.title.strip():
            self.problem("<title> が空、またはない", line=1)


def main(paths):
    problems = []
    for path in paths:
        check = Check(path)
        check.feed(Path(path).read_text(encoding="utf-8"))
        check.close()
        check.finish()
        problems += check.problems
    if problems:
        print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
