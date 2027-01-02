#!/bin/sh
# focus.sh <pane> [<sidebar pane of its window> <sidebar on?>]
# Runs on every pane focus change, so it avoids starting Python when it can.
tmux set-option -pqt "$1" @agents_seen "$(date +%s)" 2>/dev/null
if [ -n "$2" ]; then
  # F12 means "refresh now"; the pane only ever runs the sidebar
  tmux send-keys -t "$2" F12 2>/dev/null
elif [ "$3" = 1 ]; then
  exec /usr/bin/python3 -I "$(dirname "$0")/agents.py" ensure "$1"
fi
exit 0
