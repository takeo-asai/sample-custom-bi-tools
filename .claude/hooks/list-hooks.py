#!/usr/bin/env python3
"""List hooks in this directory with their `/// claude-hook` metadata."""

import pathlib
import re
import tomllib

HERE = pathlib.Path(__file__).resolve()


def read_meta(path: pathlib.Path) -> dict:
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^(\S+) /// claude-hook\s*$", line)
        if not m:
            continue
        prefix = re.escape(m.group(1))
        body = []
        for inner in lines[i + 1 :]:
            if re.match(rf"^{prefix} ///\s*$", inner):
                break
            body.append(re.sub(rf"^{prefix} ?", "", inner))
        return tomllib.loads("\n".join(body))
    return {}


rows = []
for path in sorted(HERE.parent.iterdir()):
    if not path.is_file() or path == HERE:
        continue
    meta = read_meta(path)
    rows.append(
        (
            path.name,
            meta.get("event", "-"),
            meta.get("matcher", "-"),
            meta.get("description", "-"),
        )
    )

headers = ("FILE", "EVENT", "MATCHER", "DESCRIPTION")
widths = [max(len(r[c]) for r in [headers, *rows]) for c in range(3)]
for r in [headers, *rows]:
    print("  ".join(r[c].ljust(widths[c]) for c in range(3)) + "  " + r[3])
