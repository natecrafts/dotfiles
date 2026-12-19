function source_if_exists() {
    FILE=$1 && test -e $FILE && source $FILE
}

export PATH="/usr/local/sbin:$PATH"
export PATH="$HOME/bin:$PATH"
export PATH="$HOME/opt:$PATH"
export PATH="$HOME/.local/bin:$PATH"

export XDG_CONFIG_HOME="$HOME/.config"


# -----------------------------------------------------------------------------
#                               Local Configs
# -----------------------------------------------------------------------------
source_if_exists "$HOME/.config/zsh/local.zsh"

# Add some colors
alias ls="ls --color=auto"
alias grep="grep --color=auto"

# Keep scrollback buffer when typing clear
alias clear="clear -x"

# Tab-complete hidden items
_comp_options+=(globdots)

# Vi-mode
bindkey -v

# Editor
if [ -x "$(command -v nvim)" ]; then
    alias vim=nvim
    export EDITOR=nvim
else
    export EDITOR=vim
fi

# Backward search Ctrl+R similar to bash
bindkey '^R' history-incremental-search-backward

# History
HISTFILE=~/.local/share/zsh/.history
HISTSIZE=10000
SAVEHIST=10000
setopt appendhistory

# Prompt
precmd() { print "" }
export PS1="%{%F{blue}%}%3~"$'\n'"> %{%f%}% "

[ -x "$(command -v direnv)" ] && eval "$(direnv hook zsh)"

# Go
export PATH="$PATH:/usr/local/go/bin"
if [ -x "$(command -v go)" ]; then
    export PATH="$PATH:$(go env GOPATH)/bin"
fi

# Android
export ANDROID_HOME="$HOME/sdk"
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
