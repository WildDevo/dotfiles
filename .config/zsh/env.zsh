# Exported environment. Loaded after oh-my-zsh.
export EDITOR=nvim

# Inside tmux, programs can't tell that kitty supports clickable links (tmux
# passes them through; see tmux.conf), so wt and others print plain text.
# Tell them, but only when the terminal underneath really is kitty.
if [[ -n $TMUX && -n $KITTY_WINDOW_ID ]]; then
  export FORCE_HYPERLINK=1
fi
