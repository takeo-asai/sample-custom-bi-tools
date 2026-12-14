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


def test_G2_EC売上_概要とグラフと表が表示される(screen):
    """EC 売上を開くと、売上の概要、日次の推移グラフ、カテゴリ別グラフ、内訳の表が表示される。"""
    page = screen.page
    screen.open("/dashboards/example/ec.html")
    opened = screen.snap("開いた")
    expect(page.locator("#error")).to_be_hidden()
    expect(page.locator("#kpi-total")).not_to_be_empty()
    assert set(opened["charts"]) == {"chart", "category-chart"}
    assert page.locator("#rows tr").count() > 0


def test_G3_売上分析_表示期間を変えると切り替わる(screen):
    """EC 売上分析を開くと、売上、注文数、CVR と 3 つのグラフが表示される。表示期間を変えると、数値、グラフ、内訳の表が、その期間のものに変わる。"""
    page = screen.page
    screen.open("/dashboards/example/ec-analysis.html")
    first = screen.snap("直近 28 日間（初期表示）")
    expect(page.locator("#error")).to_be_hidden()
    assert set(first["charts"]) == {"area-chart", "donut-chart", "weekly-chart"}
    expect(page.locator("#kpi-sales")).not_to_be_empty()

    screen.choose("#days", "14", "表示期間を「直近 14 日間」に変える")
    changed = screen.snap("直近 14 日間に変えた")
    expect(page.locator("#error")).to_be_hidden()
    assert changed["text"] != first["text"]
    assert changed["charts"]["area-chart"] != first["charts"]["area-chart"]
    assert changed["charts"]["weekly-chart"] != first["charts"]["weekly-chart"]


def test_G4_カテゴリ別_条件を変えて初期化で戻せる(screen):
    """EC カテゴリ別の販売動向を開くと、売上の概要とカテゴリ別のグラフが表示される。開始日を変えると期間が絞られ、前期との比較を切り替えられ、「条件を初期化」で元の表示に戻る。"""
    page = screen.page
    screen.open("/dashboards/example/ec-category.html")
    first = screen.snap("初期表示")
    expect(page.locator("#error")).to_be_hidden()
    assert set(first["charts"]) == {"weekly-chart", "compare-chart", "daily-chart"}

    screen.fill(
        page.locator("#start-date input").nth(2), "10", "開始日を 10 日に変える"
    )
    narrowed = screen.snap("開始日を変えた")
    assert narrowed["text"] != first["text"]

    screen.click(page.locator("#compare"), "「前期と並べて表示する」を切り替える")
    compared = screen.snap("前期との比較を切り替えた")
    assert compared["charts"]["compare-chart"] != narrowed["charts"]["compare-chart"]

    screen.click(page.locator("#reset"), "「条件を初期化」を押す")
    reset = screen.snap("初期化した")
    assert reset["text"] == first["text"]
    assert reset["charts"] == first["charts"]


def test_G5_パターン分析_絞り込みと内訳の表示(screen):
    """EC 売上のパターン分析を開くと、曜日×週のヒートマップが表示される。カテゴリを絞ると売上が変わり、「売上が最も高い日の内訳」を開いて閉じられる。"""
    page = screen.page
    screen.open("/dashboards/example/ec-pattern.html")
    first = screen.snap("初期表示（3 カテゴリ）")
    expect(page.locator("#error")).to_be_hidden()
    assert set(first["charts"]) == {"heatmap-chart", "scatter-chart"}

    food = page.get_by_role("checkbox", name="食品", exact=True)
    screen.click(food, "カテゴリ「食品」を外す")
    narrowed = screen.snap("「食品」を外した")
    assert narrowed["text"] != first["text"]
    assert narrowed["charts"]["heatmap-chart"] != first["charts"]["heatmap-chart"]

    screen.click(
        page.get_by_role("button", name="売上が最も高い日の内訳を見る"),
        "「売上が最も高い日の内訳を見る」を押す",
    )
    expect(page.locator("#detail")).to_be_visible()
    screen.snap("内訳を開いた")

    screen.click(page.locator("#detail .dads-modal-dialog__close"), "「閉じる」を押す")
    expect(page.locator("#detail")).to_be_hidden()
    screen.snap("内訳を閉じた")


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
