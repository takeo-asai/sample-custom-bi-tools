# 開発方針

- MVP で進め、必要になったら足す。不要なファイルは作らない。
- ツールは mise（`mise.toml`）で管理する。
- 対応環境は macOS のみ。これは前提であり、mise でチェックしない。
- 禁止事項は LLM への指示ではなく、hooks やスクリプトなどで管理する。

# デジタル庁の指針

ダッシュボードの考え方と UI は、デジタル庁の次の指針に従う。

- [ダッシュボードデザインの実践ガイドブック](https://www.digital.go.jp/resources/dashboard-guidebook)：設計の進め方、グラフの選び方、配色、チェックリスト。
- [デジタル庁デザインシステム（DADS）](https://design.digital.go.jp/dads/)：コンポーネント、カラー、タイポグラフィ、アクセシビリティ。コードスニペット（HTML 版、MIT）を、コミット SHA を固定して `package.json` から取り込んで使う。ライセンスと著作権表記は、配信するファイルと一緒に置く（`app/static/vendor/dads/LICENSE`）。
- [policy-dashboard-assets](https://github.com/digital-go-jp/policy-dashboard-assets)：Power BI のデザインテンプレートとテーマ。グラフ（ECharts のテーマ、KPI カード）の見た目の参考にする。公共データ利用規約（第 1.0 版）。
