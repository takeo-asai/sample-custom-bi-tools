# このプロジェクトの制約

## 配信とセキュリティ

- CSP は固い：`script-src 'self'`、`style-src 'self'`。JS、CSS、フォントは、自サーバーから配信する（`/vendor/...`）。
- 例外は `style-src-attr 'unsafe-inline'` だけ（`app/security.py`）。`dads-scroll-shadow` と、`date-picker` のポップオーバーの `style` 属性のため。HTML に `style` 属性を書かない（`hk` の `no_style_attribute` が確認する。`date-picker` のポップオーバーだけ許す）。
- 外部（CDN）から読み込まない。DADS の見本が外部のポリフィルを使う場合は、読み込まず、JS で代える。
- HTML は静的ファイル。サーバーでデータを埋め込まない。
- データは `fetch("/api/...")` で取得する。DOM には `textContent` と `createElement` を使う。

## 取得失敗

`notification-banner`（エラー）を表示する。`app/static/dashboards/example/ec.html` の `#error` の書き方に合わせる。
