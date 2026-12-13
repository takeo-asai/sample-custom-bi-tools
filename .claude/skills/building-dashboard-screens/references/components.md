# 用途と DADS のコンポーネント

DADS: https://design.digital.go.jp/dads/

## 用途から選ぶ

| 用途 | コンポーネント |
|---|---|
| ページ、セクションの見出し | `heading` |
| 現在位置 | `breadcrumb` |
| 画面全体の定義、補足（グラフの注記は除く） | `description-list` |
| 補足、グラフのデータ表 | `disclosure` の中に `table` |
| 表（横スクロールの影） | `table` と `dads-scroll-shadow` |
| 選択（区分） | `select` |
| 日付、期間 | `date-picker`、`calendar` |
| 操作 | `button` |
| 画面内の切り替え | `tab` |
| エラー、お知らせ | `notification-banner` |
| 分類ラベル | `chip-label` |
| 一覧、リンク | `list`、`link` |

表にない用途は、`node_modules/dads-html/src/components/` のディレクトリ一覧を確認する。

KPI カードは DADS のコンポーネントではない。[charts.md](charts.md) の「KPI カード」に従う。

## 実ファイルの場所

- 元: `node_modules/dads-html/src/components/<名前>/`
- 配信用: `app/static/vendor/dads/components/<名前>/`（`mise run vendor` で作られる）

## 依存があるもの

- `date-picker` のカレンダー付きは、`calendar`、`button`、`select` の CSS と JS も必要。
- `calendar` は、`button` と `select` の CSS が必要。
- JS を持つコンポーネントは、`<script type="module" src="...">` で読み込む。読み込むと自動で登録される。
