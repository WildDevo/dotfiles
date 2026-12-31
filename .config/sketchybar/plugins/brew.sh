#!/bin/bash

source "$HOME/.config/sketchybar/colors.sh"

# If the check itself fails, show a grey "!" rather than a count of 0, which
# would look like "everything is up to date".
if ! OUTDATED="$(brew outdated 2>/dev/null)"; then
  sketchybar --set "$NAME" label="!" icon.color="$GREY"
  exit 0
fi
COUNT=$(printf '%s' "$OUTDATED" | grep -c .)

COLOR=$RED

case "$COUNT" in
  [3-5][0-9]) COLOR=$ORANGE
  ;;
  [1-2][0-9]) COLOR=$YELLOW
  ;;
  [1-9]) COLOR=$WHITE
  ;;
  0) COLOR=$GREEN
     COUNT=􀆅
  ;;
esac

sketchybar --set $NAME label="${COUNT}" icon.color=$COLOR
