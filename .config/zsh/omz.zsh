# oh-my-zsh. Custom plugins/themes (powerlevel10k, zsh-autosuggestions,
# zsh-syntax-highlighting) live in $ZSH/custom and are not tracked here.
export ZSH="$HOME/.oh-my-zsh"
ZSH_THEME="powerlevel10k/powerlevel10k"
# zsh-syntax-highlighting goes last, as its docs require. On zsh >= 5.8 it
# hooks redraws so order barely matters, but older zsh wraps only the widgets
# that already exist when it loads.
plugins=(git asdf zsh-autosuggestions zsh-syntax-highlighting)
# Suggest from history first; when nothing matches, from what Tab would complete.
ZSH_AUTOSUGGEST_STRATEGY=(history completion)
source $ZSH/oh-my-zsh.sh
