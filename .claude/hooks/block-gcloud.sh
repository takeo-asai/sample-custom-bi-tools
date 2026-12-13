#!/usr/bin/env bash
# /// claude-hook
# event = "PreToolUse"
# matcher = "Bash"
# description = "Claude から gcloud を実行させない"
# ///
set -euo pipefail

cmd=$(jq -r '.tool_input.command // ""')

if grep -Eq '(^|[^[:alnum:]_.-])gcloud([^[:alnum:]_.-]|$)' <<<"$cmd"; then
  echo "gcloud は Claude から実行できません。必要ならユーザーが実行してください。" >&2
  exit 2
fi
