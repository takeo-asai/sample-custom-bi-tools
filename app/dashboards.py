import html
import re
from pathlib import Path

from fastapi import APIRouter

DASHBOARDS_DIR = Path(__file__).parent / "static" / "dashboards"
TITLE = re.compile(r"<title>(.*?)</title>", re.DOTALL | re.IGNORECASE)

router = APIRouter()


@router.get("/dashboards")
def list_dashboards() -> list[dict[str, str]]:
    """List the dashboard pages (static/dashboards/*.html) with the title from each <title>."""
    items = []
    for path in sorted(DASHBOARDS_DIR.glob("*.html")):
        match = TITLE.search(path.read_text(encoding="utf-8"))
        title = html.unescape(match.group(1).strip()) if match else path.stem
        items.append(
            {"name": path.stem, "title": title, "path": f"/dashboards/{path.name}"}
        )
    return items
