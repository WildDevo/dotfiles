# CLI tools that hook into the shell. Each block is skipped if the tool isn't
# installed (brew install fzf worktrunk zoxide).

# fzf: Ctrl-R fuzzy history, Ctrl-T insert a file path, Alt-C cd into a subdir
# (Alt = left Option, via kitty's macos_option_as_alt).
if (( $+commands[fzf] )); then
  if (( $+commands[fd] )); then
    # fd skips .gitignored files and is much faster than find
    export FZF_DEFAULT_COMMAND='fd --type f --hidden --follow --exclude .git'
    export FZF_CTRL_T_COMMAND=$FZF_DEFAULT_COMMAND
    export FZF_ALT_C_COMMAND='fd --type d --hidden --follow --exclude .git'
  fi
  # Catppuccin Frappé. No bg colour, so kitty's translucent background shows
  # through (same as herdr's panel_bg = "reset").
  export FZF_DEFAULT_OPTS="--height=40% --layout=reverse --border=rounded \
--color=bg+:#414559,fg:#c6d0f5,fg+:#c6d0f5,hl:#e78284,hl+:#e78284 \
--color=info:#ca9ee6,prompt:#ca9ee6,pointer:#f2d5cf,spinner:#f2d5cf \
--color=marker:#babbf1,header:#e78284,selected-bg:#51576d \
--color=border:#737994,label:#c6d0f5"
  source <(fzf --zsh)
fi

# SketchyBar's outdated-packages counter (items/brew.sh) only refreshes on the
# brew_update event, so send it after brew commands that change the count.
if (( $+commands[sketchybar] )); then
  brew() {
    command brew "$@"
    local ret=$?
    case $1 in
      update|upgrade|install|reinstall|uninstall|remove|rm)
        sketchybar --trigger brew_update >/dev/null 2>&1 ;;
    esac
    return $ret
  }
fi

# worktrunk (wt): git worktrees for parallel agents. The wrapper lets
# `wt switch` change this shell's directory; also loads completions.
# `wt config shell install` would append this to zshrc instead.
if (( $+commands[wt] )); then
  eval "$(command wt config shell init zsh)"
fi

# zoxide: `z <part of a path>` jumps to the best match among dirs you've
# visited; `zi` picks one with fzf. Its docs ask for it to load last.
if (( $+commands[zoxide] )); then
  eval "$(zoxide init zsh)"
fi
