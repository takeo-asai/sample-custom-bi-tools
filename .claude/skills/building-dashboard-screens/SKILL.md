---
name: building-dashboard-screens
description: デジタル庁のダッシュボードの指針と DADS に従って、ダッシュボードの画面（app/static/dashboards/*.html とその JS）を作成、修正します。DADS のコンポーネントと ECharts のグラフを選び、実装して確認します。画面、ダッシュボード、グラフ、HTML の作成や修正を頼まれた時に使います。API、集計、インフラの変更には使いません。
---

# ダッシュボード画面の作成と修正

## 前提

- UI は DADS のコンポーネント、グラフは ECharts（素の JS）で作る。
- **DADS のコンポーネントは、そのまま使うだけ。作らない、修正しない。**
- 見本の画面を、書き方の参考にする：`app/static/dashboards/example/ec.html`、`app/static/js/dashboards/example/ec.js`、API は `app/example/ec.py`。
- `example` 配下は見本。追記も修正もしない。新しい画面は `app/static/dashboards/` に、その JS は `app/static/js/dashboards/` に作る。

## ワークフロー

次のチェックリストをコピーして、進捗を記録する。

```
- [ ] 1. 目的を確認する
- [ ] 2. 必要な情報を一覧にする
- [ ] 3. グラフとコンポーネントを選ぶ
- [ ] 4. レイアウトを決める
- [ ] 5. 実装する
- [ ] 6. シナリオを追加する
- [ ] 7. 確認する
```

### 1. 目的を確認する

次を利用者に聞く。分からないまま作らない。

- 何を判断するための画面か。
- 誰が、いつ、どの端末で見るか。

### 2. 必要な情報を一覧にする

情報ごとに、見せたいことを決める：時間による変化、数量の比較、構成比、単一の値のどれか。比較対象（目標値、前年値、前期比など）も書く。

次に、必要なデータを返す API が既存にあるかを確認する（`app/` 配下の `*.py`、`/api/...`）。

- ある場合: その API の返す形に合わせて画面を作る。
- ない場合: API の作成は、このスキルの対象外。作らずに、利用者に確認する（API を別に依頼するか、画面だけ先に作るか）。

### 3. グラフとコンポーネントを選ぶ

- グラフ: [references/charts.md](references/charts.md) の表から選ぶ。2 軸の要望は、同じファイルの条件に従う。
- コンポーネント: [references/components.md](references/components.md) の表から選ぶ。
- 選べない、または表にない要望は、利用者に確認する。

#### DADS のコンポーネントで実現できない場合

1. 「DADS のコンポーネントでは実現できません」と返す。代替を自作しない。
2. 利用者が「どうしても必要」と特別に指示した場合は、理由を確認する。
3. 理由が明確なら、追加する。追加の理由と範囲を、HTML のコメントに残す。
4. 理由が曖昧なら、追加せず、その旨を返す。

### 4. レイアウトを決める

[references/layout.md](references/layout.md) の設計の原則、配置、グリッドに従う。

### 5. 実装する

1. 使うコンポーネントの実ファイルを読む：`node_modules/dads-html/src/components/<名前>/`。`node_modules` がなければ `mise run vendor` を実行する。
2. 実ファイルのマークアップを、そのまま写す。記憶で書かない。
3. `<head>` で、使うコンポーネントの CSS と JS だけを読み込む：`/vendor/dads/components/<名前>/<名前>.css`。
4. 使ったコンポーネントの直前に、`<!-- component: 名前 -->` を書く。
5. ページの枠と間隔は `app/static/css/app.css` に書く。DADS のスタイルは、上書きしない。
6. グラフ（KPI カードを含む）の JS は `app/static/js/dashboards/<画面>.js` に、素の ES モジュールで書く。API は数値を返し、画面が表示する。説明は HTML に書く。書き方は [references/charts.md](references/charts.md)、色は [references/colors.md](references/colors.md) に従う。
7. プロジェクトの制約は [references/constraints.md](references/constraints.md) に従う。

### 6. シナリオを追加する

作った画面（修正した場合は、変わった振る舞い）のシナリオを、`tests/e2e/` に追加する。

1. 画面を開いてから、主要な操作を終えるまでの流れを、1 つのテストにする（ゴールデンパス）。細かい JS や CSS のテストは書かない。
2. テストの docstring は、維持したい振る舞いを、日本語の 1 文で書く（「〜すると、〜になる」）。レポートに、そのまま表示される。
3. 操作は `screen.click(...)` と `screen.choose(...)` で書き、操作の説明を渡す。手順ごとに `screen.snap("…")` で記録する。
4. 書き方は `tests/e2e/test_golden_path.py` の既存のテストに合わせる。

### 7. 確認する

1. `mise run dev` で起動し、ブラウザで `/` と作った画面を開く。コンソールに、エラーと CSP 違反が出ていないこと。
2. 幅 500px 程度で、1 カラムになり、横スクロールが出ないこと。
3. [references/review-checklist.md](references/review-checklist.md) を確認する。
4. `hk check --all` が通ること。
5. `mise run e2e` が通ること。

ダッシュボードの一覧には、`app/static/dashboards/` 配下（サブディレクトリを含む）に `*.html` を置くだけで載る。一覧の更新は不要。
