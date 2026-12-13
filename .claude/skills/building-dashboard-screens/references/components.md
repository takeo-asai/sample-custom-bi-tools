# 用途と DADS のコンポーネント

DADS: https://design.digital.go.jp/dads/

## 用途から選ぶ

| 用途 | コンポーネント |
|---|---|
| ページ、セクションの見出し | `heading` |
| 現在位置 | `breadcrumb` |
| 画面全体の定義、補足（グラフの注記は除く） | `description-list` |
| 補足の折りたたみ | `disclosure` |
| 表（横スクロールの影） | `table` と `dads-scroll-shadow`。全幅にするには `.dads-table` に `table-full` を付ける |
| 選択（区分、項目が多い時） | `select` |
| 選択（1 つ、項目が少ない時） | `radio` |
| 選択（複数） | `checkbox`。少なくとも 1 つ必要なら、最後の 1 つを外せなくする |
| 切り替え（オン、オフ） | `switch`（`switch-on-off`） |
| 項目名、補足、エラーの付いた入力 | `form-control-label`。`select`、`radio`、`checkbox`、`switch`、`date-picker` を包む |
| 日付、期間 | `date-picker`、`calendar` |
| 操作 | `button` |
| 詳細の表示（別の面に出す） | `modal-dialog` |
| データの読み込み中 | `progress-indicator` |
| 画面内の切り替え | `tab` |
| エラー、お知らせ | `notification-banner` |
| 分類ラベル | `chip-label` |
| 一覧、リンク | `list`、`link` |

表にない用途は、`node_modules/dads-html/src/components/` のディレクトリ一覧を確認する。

数値を見せるカード（KPI）は、`card` の作例「ダッシュボードのようなカード」。コードは公開されていない。[charts.md](charts.md) の「KPI カード」に従う。

## 実ファイルの場所

- 元: `node_modules/dads-html/src/components/<名前>/`
- 配信用: `app/static/vendor/dads/components/<名前>/`（`mise run vendor` で作られる）

## 依存があるもの

- `date-picker` のカレンダー付きは、`calendar`、`button`、`select` の CSS と JS も必要。
- `calendar` は、`button` と `select` の CSS が必要。
- JS を持つコンポーネントは、`<script type="module" src="...">` で読み込む。読み込むと自動で登録される。
