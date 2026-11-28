#!/usr/bin/env bash

set -euo pipefail

INPUT=$(cat)

cd "$(git rev-parse --show-toplevel)"

mapfile -t FILES < <(
    jq -r '.tool_input.command // empty' <<< "$INPUT" |
    sed -nE 's/^\*\*\* (Add File|Update File|Move to): (.*\.py)$/\2/p' |
    sort -u
)

for FILE in "${FILES[@]}"; do
    [[ -f "$FILE" ]] || continue

    uv run ruff check --fix -- "$FILE" >&2 || true

    uv run ruff format -- "$FILE" >&2
done