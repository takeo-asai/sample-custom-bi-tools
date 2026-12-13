"""<html lang="ja"> であることを確認する。

画面の言語は日本語。
使い方: python scripts/checks/html-lang.py ファイル...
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
        self.seen_html = False
        self.lang = None

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        if tag == "html":
            self.seen_html = True
            self.lang = dict(attrs).get("lang")

    def finish(self):
        if self.seen_html and self.lang != "ja":
            self.problem('<html lang="ja"> にする', line=1)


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
