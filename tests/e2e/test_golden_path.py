"""The golden paths: what a person does from the list to the result they came for.

Each test name and docstring is read in the report by the product owner: write them as the
behavior to keep, in plain Japanese.
"""

from playwright.sync_api import expect

TITLE_PREFIX = "【例】"


def test_G1_一覧から画面を開く(screen):
    """ダッシュボード一覧に 5 画面が「【例】」付きで並び、どれを選んでも、その画面が開く。"""
    page = screen.page
    screen.open("/")
    links = page.locator("#dashboards a")
    expect(links).to_have_count(5)
    screen.snap("一覧")
    titles = links.all_inner_texts()
    assert all(title.startswith(TITLE_PREFIX) for title in titles)

    for title in titles:
        screen.click(
            page.get_by_role("link", name=title, exact=True), f"「{title}」を選ぶ"
        )
        expect(page.get_by_role("heading", level=1)).to_have_text(title)
        screen.snap(f"{title} を開いた")
        expect(page.locator("#error")).to_be_hidden()
        screen.note("ブラウザの「戻る」で一覧に戻る")
        page.go_back()
        screen.settle()


def test_G6_増減要因_表示期間を変えると切り替わる(screen):
    """EC 売上の増減要因を開くと、ウォーターフォール図とファネル図が表示される。表示期間を変えると、売上と両方の図が、その期間のものに変わる。"""
    page = screen.page
    screen.open("/dashboards/example/ec-driver.html")
    first = screen.snap("直近 28 日間（初期表示）")
    expect(page.locator("#error")).to_be_hidden()
    assert set(first["charts"]) == {"waterfall-chart", "funnel-chart"}

    screen.choose("#days", "7", "表示期間を「直近 7 日間」に変える")
    changed = screen.snap("直近 7 日間に変えた")
    expect(page.locator("#error")).to_be_hidden()
    assert changed["text"] != first["text"]
    assert changed["charts"]["waterfall-chart"] != first["charts"]["waterfall-chart"]
    assert changed["charts"]["funnel-chart"] != first["charts"]["funnel-chart"]
