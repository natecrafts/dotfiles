[ -x "$(command -v direnv)" ] && eval "$(direnv hook zsh)"

# Go
export PATH="$PATH:/usr/local/go/bin"
if [ -x "$(command -v go)" ]; then
    export PATH="$PATH:$(go env GOPATH)/bin"
fi

# Android
if [[ $(uname) == "Darwin" ]]; then
    export ANDROID_HOME="$HOME/Library/Android/sdk"
else
    export ANDROID_HOME="$HOME/.local/share/android/sdk"
fi

# Useful commands
# Create an archive from a git commit:
# > git archive --format zip -o "$(basename $PWD).zip" HEAD
# List files/directories sorted by size
# > du -sh * | sort -rh
