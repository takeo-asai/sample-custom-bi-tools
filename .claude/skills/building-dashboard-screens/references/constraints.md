# このプロジェクトの制約

## 配信とセキュリティ

- 外部 CDN の禁止。JS、CSS、フォントは、自サーバーから配信する（`/vendor/...`）。
- CSP は固い：`script-src 'self'`、`style-src 'self'`。HTML の次のものは動かない。
  - インラインの `<script>`、`<style>`。
  - `onclick=` などのイベント属性。
- `style="..."` の属性だけは許可されている（`dads-scroll-shadow` のため）。自分では書かない。
- CSSOM（`element.style.x = ...`）は使える。
- HTML は静的ファイル。サーバーでデータを埋め込まない。
- データは `fetch("/api/...")` で取得する。DOM には `textContent` と `createElement` を使い、`innerHTML` にデータを入れない。

## Custom Element

- 使うのは、DADS が提供するものだけ（`dads-scroll-shadow`、`dads-tab`、`dads-date-picker`、`dads-calendar` など）。
- ECharts を包む要素は作らない。

## 取得失敗

`notification-banner`（エラー）を表示する。`app/static/dashboards/example/ec.html` の `#error` の書き方に合わせる。
