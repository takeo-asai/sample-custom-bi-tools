import html
import re
from pathlib import Path

from fastapi import APIRouter

DASHBOARDS_DIR = Path(__file__).parent / "static" / "dashboards"
TITLE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)

router = APIRouter()


@router.get("/dashboards")
def list_dashboards() -> list[dict[str, str]]:
    """List the dashboard pages (static/dashboards/**/*.html) with the title from each <title>."""
    items = []
    for path in sorted(DASHBOARDS_DIR.rglob("*.html")):
        match = TITLE.search(path.read_text(encoding="utf-8"))
        relative = path.relative_to(DASHBOARDS_DIR)
        name = relative.with_suffix("").as_posix()
        title = html.unescape(match.group(1).strip()) if match else name
        items.append(
            {"name": name, "title": title, "path": f"/dashboards/{relative.as_posix()}"}
        )
    return items
