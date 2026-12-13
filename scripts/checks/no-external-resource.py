"""外部（http(s):// や //）から資源を読み込んでいないことを確認する。

外部 CDN は使わない。JS、CSS、フォントは自サーバーの /vendor から配信する。
<a href> はリンクなので対象外。読み込む属性（<link href>、<script src>、<img src> など）だけを見る。
使い方: python scripts/checks/no-external-resource.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

LOADING = {
    "link": ("href",),
    "script": ("src",),
    "img": ("src", "srcset"),
    "source": ("src", "srcset"),
    "iframe": ("src",),
    "audio": ("src",),
    "video": ("src", "poster"),
    "embed": ("src",),
    "object": ("data",),
}
EXTERNAL = re.compile(r"^\s*(https?:)?//", re.IGNORECASE)


class Check(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path = path
        self.problems = []

    def problem(self, message, line=None):
        self.problems.append(f"{self.path}:{line or self.getpos()[0]}: {message}")

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        for name in LOADING.get(tag, ()):
            if EXTERNAL.match(attributes.get(name) or ""):
                self.problem(
                    f"<{tag} {name}> が外部から読み込んでいる。/vendor から配信する"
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
