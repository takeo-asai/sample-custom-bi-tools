# グラフの色

出典: https://www.digital.go.jp/resources/dashboard-guidebook/color-palette/color-code

ここにない色（Light Blue、Cyan、Green、Orange、Red のパレット）は、出典のページを確認する。

## テーマの適用

グラフの色と書式は、デジタル庁の Power BI テーマ（Blue）に合わせた ECharts のテーマ `digital-agency`（`app/static/js/lib/chart-theme.js`）が決める。参照元: https://github.com/digital-go-jp/policy-dashboard-assets 。

- 系列の色の順序: `#0017C1`、`#3460FB`、`#7096F8`、`#C5D7FB`。
- Blue 400（`#7096F8`）以下は、背景に対して 3:1 を下回る。線と棒には、最初の 2 色を使う。

## 基本のパレット（Blue）

| 役割 | 色 |
|---|---|
| 主要データ（Primary） | Blue 900 `#0017C1`、Blue 600 `#3460FB`、Blue 400 `#7096F8`、Blue 200 `#C5D7FB` |
| 強調、複数系列の区別（Secondary） | Yellow 800 `#A58000`、Yellow 600 `#D2A400`、Yellow 400 `#FFC700` |
| 比較対象など控えめなもの（Neutral） | Solid Gray 800 `#333333`、600 `#666666`、536 `#767676`、400 `#999999`、200 `#CCCCCC` |

## セマンティック

- Success `#197A4B`
- Error `#CE0000`
- 増加、減少などは、出典のページの Positive、Negative を確認する。

## 背景とテキスト

- 背景（Standard）`#F8F8FB`、操作 UI の背景（Control）`#F1F1F4`
- テキスト `#000000`、補足（Label）`#626264`、リンク `#0017C1`

## コントラスト

- グラフの色と背景: 3:1 以上。
- 数値のテキスト: 背景に対して 4.5:1 以上。
- 3:1 を確保できない色は、色の領域の近くに数値を入れる、または、ホバーとフォーカスで数値を表示する。
- 色だけで区別しない。線の種類、マーカーの形、模様も変える。
