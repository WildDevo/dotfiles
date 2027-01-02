#!/usr/bin/env bash
# tmux-agents: a sidebar and popup for tmux sessions and the coding agents
# running in them. Loaded from tmux.conf with `run`; safe to run again.

dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
py="/usr/bin/python3 -I '$dir/scripts/agents.py'"

option() {
  local value
  value="$(tmux show-option -gqv "$1")"
  printf '%s' "${value:-$2}"
}

tmux bind-key "$(option @agents_sidebar_key a)" run-shell -b "$py toggle '#{pane_id}'"
tmux bind-key "$(option @agents_popup_key A)" display-popup -E -w 80% -h 70% -T ' sessions and agents ' \
  -d '#{pane_current_path}' "$py popup '#{pane_id}'"
tmux bind-key "$(option @agents_jump_key g)" run-shell -b "$py jump '#{pane_id}'"

# Agents that finished before this moment count as seen
[ -n "$(tmux show-option -gqv @agents_since)" ] || tmux set-option -g @agents_since "$(date +%s)"

# Moving between panes records when each was last looked at, wakes the
# sidebar in the window you arrive in, and creates it there if it's missing.
# The [90] slot leaves other hooks on the same events alone.
tmux set-hook -g 'pane-focus-in[90]' "run-shell -b \"sh '$dir/scripts/focus.sh' '#{pane_id}' '#{@agents_sidebar_pane}' '#{@agents_sidebar}'\""
tmux set-hook -g 'pane-focus-out[90]' "run-shell -b \"sh '$dir/scripts/focus.sh' '#{pane_id}'\""
