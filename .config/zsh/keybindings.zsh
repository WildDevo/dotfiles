# Option+Left/Right move by word. kitty (macos_option_as_alt) sends xterm
# Alt+arrow codes; oh-my-zsh only binds the Ctrl+arrow ones.
bindkey '^[[1;3D' backward-word
bindkey '^[[1;3C' forward-word
