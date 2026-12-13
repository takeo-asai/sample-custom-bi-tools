"""onclick= などのイベント属性がないことを確認する。

CSP の script-src 'self' で、イベント属性は動かない。JS ファイルで addEventListener を使う。
使い方: python scripts/checks/no-event-attribute.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

EVENT_ATTRIBUTE = re.compile(r"^on[a-z]+$")


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        for name, _ in attrs:
            if EVENT_ATTRIBUTE.match(name):
                self.problem(
                    f"<{tag}> にイベント属性 {name} がある。addEventListener を使う"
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
