#!/bin/sh
set -eu

if ! command -v zsh >/dev/null 2>&1; then
    echo "zsh not found; skipping syntax check"
    exit 0
fi

status=0
for file in "$@"; do
    if ! zsh -n "$file"; then
        status=1
    fi
done
exit "$status"
