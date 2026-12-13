"""JS で innerHTML を使っていないことを確認する。

データを DOM に入れるときは、textContent と createElement を使う（XSS の防止）。
コメントの中の innerHTML は対象外。
使い方: python scripts/checks/no-innerhtml.py ファイル...
問題があれば「ファイル:行: 説明」を出力して、終了コード 1 で終わる。
"""

import re
import sys
from pathlib import Path


def main(paths):
    problems = []
    for path in paths:
        in_block_comment = False
        for number, line in enumerate(
            Path(path).read_text(encoding="utf-8").splitlines(), 1
        ):
            code = line
            if in_block_comment:
                if "*/" not in code:
                    continue
                code = code.split("*/", 1)[1]
                in_block_comment = False
            code = re.sub(r"/\*.*?\*/", "", code)
            if "/*" in code:
                code = code.split("/*", 1)[0]
                in_block_comment = True
            code = code.split("//", 1)[0]
            if "innerHTML" in code:
                problems.append(
                    f"{path}:{number}: innerHTML を使っている。textContent と createElement を使う"
                )
    if problems:
        print("\n".join(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
