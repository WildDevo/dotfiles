# History. oh-my-zsh (lib/history.zsh) already sets share_history,
# extended_history, hist_ignore_space, hist_verify, ... but keeps only 10k lines
# on disk. Raise the limits and drop repeats so fzf's Ctrl-R has a long, clean
# list to search. HISTFILE stays ~/.zsh_history (set by /etc/zshrc).
HISTSIZE=100000             # lines kept in memory
SAVEHIST=100000             # lines kept in ~/.zsh_history
setopt hist_ignore_all_dups # re-running a command drops its older copy
setopt hist_reduce_blanks   # squeeze extra spaces before saving
