#!/usr/bin/env bash
# /// claude-hook
# event = "Stop"
# description = "Claude の応答終了時に変更ファイルへ hk check を実行し、失敗したら修正させる"
# ///
set -euo pipefail

input=$(cat)

# Stop hook で差し戻した後の再停止では、無限ループを避けるため止めない
if [ "$(jq -r '.stop_hook_active // false' <<<"$input")" = "true" ]; then
  exit 0
fi

cd "$CLAUDE_PROJECT_DIR"

if ! out=$(mise x -- hk check --no-progress 2>&1); then
  printf 'hk check に失敗しました。修正してください。\n%s\n' "$out" >&2
  exit 2
fi
