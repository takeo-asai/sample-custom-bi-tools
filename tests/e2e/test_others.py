"""The behaviors around the golden paths: narrow screens, failures, and the limits of the controls."""

from playwright.sync_api import expect

PAGES = [
    "ec",
    "ec-analysis",
    "ec-category",
    "ec-driver",
    "ec-pattern",
]


def test_S2_幅が狭くても横にはみ出さない(screen):
    """どの画面も、幅 500px で、横スクロールが出ない。"""
    page = screen.page
    page.set_viewport_size({"width": 500, "height": 800})
    for name in PAGES:
        screen.open(f"/dashboards/example/{name}.html")
        screen.snap(name)
        width = page.evaluate("[document.documentElement.scrollWidth, innerWidth]")
        assert width[0] <= width[1], f"{name}: {width}"


def test_S3_データを取得できないとき_エラーを表示する(screen):
    """データを取得できないとき、どの画面も、エラーメッセージを表示する。"""
    page = screen.page
    page.route("**/api/example/**", lambda route: route.fulfill(status=500, body="{}"))
    for name in PAGES:
        screen.open(f"/dashboards/example/{name}.html")
        screen.snap(name)
        expect(page.locator("#error")).to_be_visible()
    # The failures are what this test makes on purpose.
    screen.problems.clear()


def test_S4_パターン分析_カテゴリは最後の1つを外せない(screen):
    """EC 売上のパターン分析で、カテゴリを外していくと、最後の 1 つは外せない。"""
    page = screen.page
    screen.open("/dashboards/example/ec-pattern.html")
    for name in ["食品", "衣料品"]:
        screen.click(
            page.get_by_role("checkbox", name=name, exact=True), f"「{name}」を外す"
        )
    before = screen.snap("2 つ外した")
    last = page.get_by_role("checkbox", name="家電", exact=True)
    screen.click(last, "最後の「家電」も外そうとする")
    after = screen.snap("最後の 1 つを外そうとした")
    expect(last).to_be_checked()
    assert after["text"] == before["text"]


def test_S5_カテゴリ別_週別グラフを金額と構成比で切り替える(screen):
    """EC カテゴリ別の販売動向で、週別グラフを「金額」と「構成比」で切り替えられる。"""
    page = screen.page
    screen.open("/dashboards/example/ec-category.html")
    amount = screen.snap("金額（初期表示）")
    screen.click(page.get_by_role("radio", name="構成比（%）"), "「構成比（%）」を選ぶ")
    share = screen.snap("構成比にした")
    expect(page.locator("#weekly-unit")).to_have_text("%")
    assert share["charts"]["weekly-chart"] != amount["charts"]["weekly-chart"]
    screen.click(page.get_by_role("radio", name="金額（円）"), "「金額（円）」に戻す")
    back = screen.snap("金額に戻した")
    assert back["charts"]["weekly-chart"] == amount["charts"]["weekly-chart"]


def test_S6_売上分析_内訳の表をタブで切り替える(screen):
    """EC 売上分析の内訳の表を、「カテゴリ別」と「週別」のタブで切り替えられる。"""
    page = screen.page
    screen.open("/dashboards/example/ec-analysis.html")
    expect(page.locator("#detail-category")).to_be_visible()
    screen.snap("カテゴリ別（初期表示）")
    screen.click(page.locator("[data-js-tab]").nth(1), "「週別」のタブを選ぶ")
    expect(page.locator("#detail-weekly")).to_be_visible()
    expect(page.locator("#detail-category")).to_be_hidden()
    screen.snap("週別にした")
    screen.click(page.locator("[data-js-tab]").nth(0), "「カテゴリ別」のタブに戻す")
    expect(page.locator("#detail-category")).to_be_visible()
    screen.snap("カテゴリ別に戻した")
