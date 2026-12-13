# このプロジェクトの制約

## 配信とセキュリティ

- CSP は固い：`script-src 'self'`、`style-src 'self'`。JS、CSS、フォントは、自サーバーから配信する（`/vendor/...`）。
- HTML は静的ファイル。サーバーでデータを埋め込まない。
- データは `fetch("/api/...")` で取得する。DOM には `textContent` と `createElement` を使う。

## 取得失敗

`notification-banner`（エラー）を表示する。`app/static/dashboards/example/ec.html` の `#error` の書き方に合わせる。
