# PATH. Loaded before oh-my-zsh so plugins (e.g. asdf) can find Homebrew tools;
# the asdf plugin then adds its own shims dir. Every line prepends, so later
# lines take priority. /usr/local/bin is already on PATH via /etc/paths.

# Keep one copy of each entry. Nested shells (tmux panes, nvim :terminal)
# inherit PATH and prepend everything again; the new, front copy wins.
typeset -U path PATH

export PATH="$HOME/.local/bin:$PATH"
export PATH="/opt/homebrew/bin:$PATH"

# GNU coreutils & friends from Homebrew, ahead of the BSD versions
for d in /opt/homebrew/opt/*/libexec/gnubin(N); do export PATH=$d:$PATH; done
# I actually like that man grep gives the BSD grep man page
#for d in /opt/homebrew/opt/*/libexec/gnuman(N); do export MANPATH=$d:$MANPATH; done
