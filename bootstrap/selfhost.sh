#!/usr/bin/env bash
# fig builds fig: publish fig's own spec to a fresh board, let two workers of
# different vendors claim every target and hand in the current commit, and let
# fig's own judge decide each one. Uses only the public fig commands.
#
#   bootstrap/selfhost.sh [WORKDIR]
#
# The commit handed in is HEAD of this repository, which already contains the
# tests and the implementation, so every target should pass on its first attempt.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$(mktemp -d)}"
mkdir -p "$WORK"
PORT="${PORT:-8765}"
# The fig command the workers and the judge use: the installed one, or the
# bundled one from a skill, e.g. FIG="python3 -I -S .agents/skills/fig/scripts/fig.pyz".
FIG="${FIG:-fig}"

export FIG_OWNER_TOKEN="owner-$RANDOM$RANDOM" FIG_AUTHOR_TOKEN="author-$RANDOM$RANDOM"
export FIG_WORKER_TOKEN="worker-$RANDOM$RANDOM" FIG_RUNNER_TOKEN="runner-$RANDOM$RANDOM"
export FIG_DB="$WORK/fig.db"
fig board serve --port "$PORT" >"$WORK/board.log" 2>&1 &
BOARD=$!
trap 'kill $BOARD 2>/dev/null || true' EXIT
for _ in $(seq 50); do curl -sf "http://127.0.0.1:$PORT/healthz" >/dev/null && break; sleep 0.2; done

export FIG_BOARD_URL="http://127.0.0.1:$PORT"
cd "$ROOT"

echo "== publish"
FIG_TOKEN="$FIG_AUTHOR_TOKEN" $FIG sync

worker() {  # name vendor
  FIG_TOKEN="$FIG_WORKER_TOKEN" FIG_WORKER="$1" FIG_VENDOR="$2" "${@:3}"
}

echo "== build"
idle=0
while [ "$idle" -lt 2 ]; do
  idle=0
  for w in "claude:anthropic" "codex:openai"; do
    name="${w%%:*}"; vendor="${w##*:}"
    if out=$(worker "$name" "$vendor" $FIG claim --json); then
      target=$(python3 -c 'import json,sys; print(json.load(sys.stdin)["target"]["id"])' <<<"$out")
      worker "$name" "$vendor" $FIG submit --target "$target" >/dev/null
      verdict=$(FIG_TOKEN="$FIG_RUNNER_TOKEN" $FIG judge --repo "$ROOT" --once)
      echo "$name ($vendor): $verdict"
    else
      idle=$((idle + 1))
    fi
  done
done

echo "== status"
FIG_TOKEN="$FIG_OWNER_TOKEN" $FIG status
