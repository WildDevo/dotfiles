# dotfiles

My macOS setup: kitty, zsh, tmux, Neovim, worktrunk, AeroSpace and SketchyBar, all themed
with [Catppuccin Frappé](https://catppuccin.com/palette).

Every tool is independent. Pick the ones you want and follow only their
sections; nothing here requires installing everything.

| Tool | What you get | Depends on |
|---|---|---|
| [kitty](#kitty) | Terminal | [MesloLGS NF font](#fonts) |
| [zsh](#zsh) | oh-my-zsh, Powerlevel10k prompt, fzf and zoxide | A Nerd Font in your terminal |
| [tmux](#tmux) | Rounded Catppuccin status bar, vim-style panes, clipboard copy | Nothing (best in kitty) |
| [Neovim](#neovim) | LSP, completion, fuzzy finding, Treesitter | A Nerd Font in your terminal |
| [worktrunk](#worktrunk) | Git worktrees for working on several branches or agents side by side | [zsh](#zsh) for its shell integration, or its own installer |
| [AeroSpace](#aerospace) | Tiling window manager | Nothing (leaves room for SketchyBar) |
| [SketchyBar](#sketchybar) | Menu bar with workspaces, media, GitHub and status items | AeroSpace for workspaces, [fonts](#fonts) |

## Before you start

These configs target **macOS on Apple Silicon** with [Homebrew](https://brew.sh)
in `/opt/homebrew`. The steps assume the repo is cloned to `~/dotfiles`;
change the paths if you put it elsewhere.

Each tool is installed by symlinking its folder into `~/.config`. The configs
refer to themselves by their `~/.config/...` paths, so they have to live there.
**If a target already exists, move it aside first**, otherwise `ln -s` puts
the link inside the existing folder:

```sh
mv ~/.config/nvim ~/.config/nvim.bak   # example, only if it exists
```

To undo a tool later, delete its symlink and move your backup back.

### Fonts

Only needed by the tools that list them above.

- **MesloLGS NF** (kitty, SketchyBar, and the Powerlevel10k prompt's icons).
  This is the Powerlevel10k build of Meslo; the `font-meslo-lg-nerd-font`
  cask has a different family name and won't match.

  ```sh
  for style in Regular Bold Italic "Bold Italic"; do
    curl -fsSLo ~/Library/Fonts/"MesloLGS NF $style.ttf" \
      "https://github.com/romkatv/powerlevel10k-media/raw/master/MesloLGS%20NF%20${style// /%20}.ttf"
  done
  ```

- **SketchyBar extras:** SF Pro, SF Symbols and the app icon font.

  ```sh
  brew install --cask font-sf-pro sf-symbols font-sketchybar-app-font
  ```

---

## kitty

```sh
brew install --cask kitty
ln -s ~/dotfiles/.config/kitty ~/.config/kitty
```

Needs [MesloLGS NF](#fonts). The Catppuccin Frappé theme ships in
`current-theme.conf`. The left Option key acts as Alt (`macos_option_as_alt`),
which the zsh and fzf bindings rely on.

kitty reloads its config automatically when the file changes.

## zsh

oh-my-zsh with the Powerlevel10k theme, autosuggestions and syntax
highlighting.

1. Install [oh-my-zsh](https://ohmyz.sh/#install).

2. Install the theme and plugins, following each one's **Oh My Zsh**
   instructions:
   - [Powerlevel10k](https://github.com/romkatv/powerlevel10k#oh-my-zsh)
   - [zsh-autosuggestions](https://github.com/zsh-users/zsh-autosuggestions/blob/master/INSTALL.md#oh-my-zsh)
   - [zsh-syntax-highlighting](https://github.com/zsh-users/zsh-syntax-highlighting/blob/master/INSTALL.md#oh-my-zsh)

   Only clone them. Skip any step that edits `~/.zshrc` (`ZSH_THEME=`,
   `plugins=(...)`), because `omz.zsh` here already sets those.

3. Link the config and point `~/.zshrc` at it:

   ```sh
   ln -s ~/dotfiles/.config/zsh ~/.config/zsh
   [ -e ~/.zshrc ] && mv ~/.zshrc ~/.zshrc.bak
   ln -s ~/.config/zsh/zshrc ~/.zshrc
   exec zsh
   ```

The prompt config is included (`p10k.zsh`). `p10k configure` saves its result
back into that file.

**Optional extras.** Each one is skipped quietly if it isn't installed.

| Install | You get |
|---|---|
| `brew install fzf fd` | Ctrl-R fuzzy history, Ctrl-T insert a file path, Alt-C jump into a subfolder (fd makes them faster and respects `.gitignore`) |
| `brew install zoxide` | `z <part of a path>` jumps to a folder you've visited before |
| `brew install worktrunk` | Shell integration for [worktrunk](#worktrunk): `wt switch` changes folders, and `wt` gets tab completion |
| `brew install asdf` | Language version manager; the oh-my-zsh plugin adds its shims |
| `brew install coreutils findutils gnu-sed gnu-tar grep` | GNU versions of `ls`, `sed`, `grep`, … ahead of macOS's BSD ones |

Heads-up: `path.zsh` puts **every** Homebrew GNU tool it finds ahead of the
macOS version, so installing one changes what that command means in your
shell.

Also included: 100,000 lines of history with duplicates removed, Option+←/→
moving by word, tab completion for Homebrew-installed tools, autosuggestions
that fall back to tab completion when history has no match, and an `ssh`
alias that sends `TERM=xterm-256color`, because many servers don't know
kitty's terminal type.

If new shells warn about insecure completion directories, Homebrew's zsh
folder is group-writable. Its documented fix:

```sh
chmod -R go-w "$(brew --prefix)/share/zsh"
```

## tmux

```sh
brew install tmux
ln -s ~/dotfiles/.config/tmux ~/.config/tmux
git clone https://github.com/tmux-plugins/tpm ~/.config/tmux/plugins/tpm
tmux
```

Inside tmux, press `prefix` then `I` (capital i) to install the plugins
(Catppuccin theme and vim-tmux-navigator). They go into
`~/.config/tmux/plugins/`, which is gitignored.

Keys (`prefix` is the default `Ctrl-b`):

| Key | Action |
|---|---|
| `prefix \|` / `prefix -` | Split side by side / top and bottom, in the current folder |
| `prefix h j k l` | Resize the pane (repeatable) |
| `prefix m` | Zoom the pane |
| `prefix Tab` | Last window |
| `prefix o` | Open the current folder in Finder |
| `prefix Ctrl-l` | Clear the screen |
| `prefix r` | Reload the config |
| `prefix a` / `prefix A` | [Sessions and agents](#sessions-and-agents): sidebar / popup |
| `prefix g` | Jump to the agent that needs you |
| `Ctrl-h j k l` | Move between panes, and between Neovim splits if you use the [Neovim](#neovim) config |
| Copy mode: `v`, `Ctrl-v`, `y` | Select, block select, copy to the macOS clipboard (stays in copy mode; `q` leaves) |

The mouse is on. The terminal settings assume kitty (true colour and curly
underlines) but work in any modern terminal.

Shift+Enter reaches programs that ask for it, such as Claude Code (newline).
In kitty this needs the [kitty](#kitty) config too, since kitty otherwise
sends Shift+Enter as a plain Enter. Detach and reattach tmux after installing,
and restart Claude Code.

### Sessions and agents

`tmux-agents/` is a small plugin that lists your tmux sessions and the Claude
Code and Codex agents running in them, with what each one is doing. It needs
`/usr/bin/python3`, which comes with the Xcode command line tools
(`xcode-select --install`).

`prefix a` opens the sidebar in every window you visit. Press it again to
focus the sidebar, and once more to close it everywhere. `prefix A` shows the
same list, plus windows, in a popup.

| State | Meaning |
|---|---|
| `?` red | Waiting for you: a permission or a question |
| `✓` green | Finished since you last looked at it |
| spinner | Working, and for how long |
| `○` grey | Idle |

| Key in the list | Action |
|---|---|
| `Enter` or click | Go to the session, window or agent |
| `j` `k`, `g` `G` | Move, first / last |
| `/` | Filter |
| `n` | New session: a name, then optionally a folder |
| `c` | New agent in a new window of the selected session (otherwise the current one) |
| `r` | Rename the session |
| `x` | End the session, or stop the agent |
| `q` | Close |

Nothing is installed into the agents. Claude Code's state comes from the files
it keeps in `~/.claude/sessions`, and Codex's from its terminal title. Neither
is a documented interface, so an update could change them; an agent whose state
can't be read shows `·`.

To change the defaults, set these in `tmux.conf` above the line that loads the
plugin: `@agents_sidebar_key`, `@agents_popup_key`, `@agents_jump_key` and
`@agents_sidebar_width` (34).

## Neovim

Needs **Neovim 0.12 or newer** (the Treesitter plugin's `main` branch requires it).

```sh
xcode-select --install   # skip if you already have the command line tools
brew install neovim ripgrep fd node tree-sitter-cli
ln -s ~/dotfiles/.config/nvim ~/.config/nvim
nvim
```

On first start lazy.nvim installs itself and every plugin at the versions in
`lazy-lock.json`. Mason then installs the language servers and Treesitter
compiles its parsers. Give it a minute, then restart Neovim.

| Dependency | Why |
|---|---|
| `ripgrep` | Live grep |
| `fd` | Faster file finding |
| `tree-sitter-cli` | Treesitter compiles its parsers with it (use Homebrew's, not npm's) |
| `node` | Mason installs most language servers with npm (TypeScript, HTML, CSS, Svelte, GraphQL, Emmet, Prisma, Pyright) |
| Xcode command line tools | A C compiler for Treesitter parsers |
| A Nerd Font in your terminal | File and diagnostic icons |

**Optional language runtimes.** Mason also tries to install these servers,
and the install fails with a notice if the runtime is missing. Install the
runtime, or delete the server from `lua/wildo/plugins/lsp/mason.lua`.

| Server | Needs |
|---|---|
| `gopls` | `brew install go` |
| `erlangls` | Erlang and rebar3 (it's built from source) |
| `elixirls` | Elixir to be useful; it only starts when `elixir` is on PATH |

Keys: the leader is `Space`. Press it and wait, and which-key lists every
mapping. A few to start with:

| Key | Action |
|---|---|
| `Space ff` / `Space fs` | Find files / live grep |
| `Space fr` | Recent files |
| `Space ee` | File explorer |
| `Space xx` | Diagnostics list |
| `gs` + motion, `gss` | Replace with the yanked text |

Files changed outside Neovim (by git or another tool) reload on their own.

## worktrunk

[worktrunk](https://worktrunk.dev) (`wt`) creates, lists, merges and removes
git worktrees, one folder per branch, so several branches or agents can be
worked on side by side.

```sh
brew install worktrunk
mkdir -p ~/.config/worktrunk
ln -s ~/dotfiles/.config/worktrunk/config.toml ~/.config/worktrunk/config.toml
```

Only the config file is linked. worktrunk also saves the commands you've
approved (`approvals.toml`) in that folder, and those stay on your machine.

New worktrees go in `~/worktrees/<repo>/<branch>`, for example
`~/worktrees/dotfiles/fix-login`. Change `worktree-path` in the config to put
them elsewhere.

`wt switch` changes your shell's folder through worktrunk's shell
integration, which the [zsh](#zsh) config loads. Without that config, run
`wt config shell install` instead.

## AeroSpace

```sh
brew install --cask nikitabobko/tap/aerospace
ln -s ~/dotfiles/.config/aerospace ~/.config/aerospace
open -a AeroSpace
```

Grant Accessibility access when macOS asks. The config starts AeroSpace at
login. If you have a `~/.aerospace.toml`, move it away: AeroSpace reports an
error when it finds two configs.

The top gap leaves room for [SketchyBar](#sketchybar). Without SketchyBar,
lower `gaps.outer.top` in `aerospace.toml` (for example to `6`). The
`sketchybar --trigger` commands in the config just do nothing when it isn't
installed.

| Key | Action |
|---|---|
| `Alt h j k l` | Focus a window |
| `Alt-Shift h j k l` | Move the window |
| `Ctrl-Alt h j k l` | Join with the neighbouring window |
| `Alt 1`…`7` / `Alt-Shift 1`…`7` | Go to a workspace / send the window there |
| `Alt-Tab` | Previous workspace |
| `Alt /` / `Alt ,` | Tiles / accordion layout |
| `Alt-Shift t` / `Alt-Shift m` | Float / fullscreen |
| `Alt -` / `Alt =` | Shrink / grow |
| `Alt s` / `Alt g` | Focus the left / right monitor |
| `Alt-Shift ;` | Service mode (reset layout, float, close others) |
| `Ctrl-Alt r` | Reload the config |

## SketchyBar

```sh
brew tap FelixKratz/formulae
brew install sketchybar jq
brew install --cask font-sf-pro sf-symbols font-sketchybar-app-font
ln -s ~/dotfiles/.config/sketchybar ~/.config/sketchybar
brew services start sketchybar
```

Also needs [MesloLGS NF](#fonts). To let the bar replace the macOS menu bar,
set **System Settings → Control Center → Automatically hide and show the
menu bar** to **Always**.

The bar picks a laptop or desktop layout depending on whether the main display
is the built-in one. Workspaces come from [AeroSpace](#aerospace); without it
that part of the bar stays empty.

**Optional items.** Each one needs something extra:

| Item | Needs |
|---|---|
| GitHub notifications bell | `brew install gh`, then `gh auth login` |
| Spotify now playing and controls | The Spotify app. macOS asks once to let SketchyBar control it |
| Click volume to switch output device | `brew install switchaudio-osx` |
| Outdated Homebrew packages (desktop layout only) | Nothing |

Reload with `sketchybar --reload`.

## License

[MIT](LICENSE)
