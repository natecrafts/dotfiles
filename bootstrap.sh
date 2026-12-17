#!/bin/sh

set -eu

fail() {
    printf 'bootstrap: %s\n' "$1" >&2
    exit 1
}

: "${HOME:?HOME is required}"
# Run from the script's directory so dotfiles.py and home resolve correctly.
# Clear CDPATH so cd doesn't search elsewhere for a relative directory.
CDPATH='' cd "$(dirname "$0")"

platform=$(uname -s)
case "$platform" in
    Darwin)
        case "$(uname -m)" in
            arm64) prefix=/opt/homebrew ;;
            x86_64) prefix=/usr/local ;;
            *) fail "unsupported Mac architecture: $(uname -m)" ;;
        esac
        brew=$prefix/bin/brew
        [ -x "$brew" ] || fail "brew is not available"
        python=$prefix/bin/python3
        if [ ! -x "$python" ]; then
            "$brew" install python3
        fi
        ;;
    Linux)
        python=/usr/bin/python3
        ;;
    *) fail "unsupported platform: $platform" ;;
esac

[ -x "$python" ] || fail "$python is not available"
"$python" -c 'import sys; sys.exit(sys.version_info < (3, 11))' ||
    fail "$python must be Python 3.11 or newer"

# The dotfiles installer requires real destination directories.
for dir in "$HOME/.local" "$HOME/.local/bin"; do
    [ ! -L "$dir" ] || fail "$dir must not be a symlink"
    mkdir -p "$dir"
done

link=$HOME/.local/bin/python3
if [ -L "$link" ]; then
    [ "$(readlink "$link")" = "$python" ] || fail "$link does not point to $python"
elif [ -e "$link" ]; then
    fail "refusing to overwrite $link"
else
    ln -s "$python" "$link"
fi

exec "$link" dotfiles.py home
