source_if_exists() {
    # `local` keeps `file` inside this function instead of leaking it globally.
    # Quoting "$file" prevents errors if a path contains spaces.
    local file=$1
    [[ -e $file ]] && source "$file"
}

# Keep PATH entries unique so re-sourcing .zshrc does not add duplicates.
# In zsh, lowercase `path` is an array tied to the uppercase `PATH` string.
typeset -U path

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

# Allow `# comments` when typing or pasting commands at the interactive prompt,
# matching bash behavior (zsh treats `#` as an error by default).
setopt INTERACTIVE_COMMENTS

# Silence the terminal bell on errors or ambiguous tab completions.
setopt NO_BEEP

# -----------------------------------------------------------------------------
#                                 Completion
# -----------------------------------------------------------------------------
# Ensure the zsh data directory exists for history and the completion cache.
[[ -d "$HOME/.local/share/zsh" ]] || mkdir -p "$HOME/.local/share/zsh"

# Prepare zsh's modern completion system (compsys) for lazy loading:
# -U disables alias expansion while loading the function.
# -z loads it using native zsh style instead of ksh style.
autoload -Uz compinit
# Run compinit to enable compsys.
# -d stores the completion cache file in ~/.local/share/zsh instead of ~/.zcompdump.
compinit -d "$HOME/.local/share/zsh/zcompdump"

# Tab-complete hidden files/directories (dotfiles).
# Must come after `compinit` because compinit initializes _comp_options.
_comp_options+=(globdots)

# Show an interactive arrow-key menu when multiple completions match.
zstyle ':completion:*' menu select

# Match completions case-insensitively (e.g. `cd doc<Tab>` matches `Documents`).
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'

# -----------------------------------------------------------------------------
#                            Line Editing / Vi-mode
# -----------------------------------------------------------------------------
# Enable vi keybindings in the shell prompt.
bindkey -v

# Reduce the wait time after pressing Esc from 400ms (default 40) to 50ms (5).
# 50ms feels instant locally while leaving room for SSH or arrow-key sequences.
export KEYTIMEOUT=5

# Make Backspace delete text that was already on the line, not only characters
# typed during the current vi insert session.
# ^? is the usual Backspace key; ^H covers terminals that send Ctrl+H.
bindkey -v '^?' backward-delete-char
bindkey -v '^H' backward-delete-char

# Treat `/` and punctuation as word boundaries (like bash) instead of zsh's
# default where `/` is part of a word.
autoload -Uz select-word-style
select-word-style bash

# Backward search Ctrl+R similar to bash (vi-mode disables it by default).
bindkey '^R' history-incremental-search-backward

# Editor
if [ -x "$(command -v nvim)" ]; then
    alias vim=nvim
    export EDITOR=nvim
else
    export EDITOR=vim
fi

# -----------------------------------------------------------------------------
#                                  History
# -----------------------------------------------------------------------------
HISTFILE="$HOME/.local/share/zsh/.history"
HISTSIZE=10000
SAVEHIST=10000
# Append new history lines to HISTFILE instead of overwriting it.
setopt appendhistory
# Write each command to HISTFILE right away while keeping separate open
# terminals independent (closer to bash than SHARE_HISTORY).
setopt INC_APPEND_HISTORY
# Skip consecutive duplicate commands (like bash's HISTCONTROL=ignoredups).
setopt HIST_IGNORE_DUPS
# Skip commands starting with a space (like bash's HISTCONTROL=ignorespace).
setopt HIST_IGNORE_SPACE
# Remove extra whitespace from commands before saving them to history.
setopt HIST_REDUCE_BLANKS

# -----------------------------------------------------------------------------
#                                   Prompt
# -----------------------------------------------------------------------------
# Print a blank line before each prompt.
precmd() { print "" }
# %{%F{blue}%} ... %{%f%} sets blue text then resets color.
# %3~ shows the last 3 path components with ~ for $HOME.
# $'\n' inserts a newline before the "> " marker.
PS1="%{%F{blue}%}%3~"$'\n'"> %{%f%}"
