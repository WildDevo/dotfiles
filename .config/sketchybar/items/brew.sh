#!/bin/bash

# Refreshes on the brew_update event, which the brew() wrapper in
# ~/.config/zsh/tools.zsh sends after brew update/upgrade/install/uninstall.

brew=(
  icon=􀐛
  label=?
  padding_right=10
  script="$PLUGIN_DIR/brew.sh"
)

sketchybar --add event brew_update \
           --add item brew right   \
           --set brew "${brew[@]}" \
           --subscribe brew brew_update

