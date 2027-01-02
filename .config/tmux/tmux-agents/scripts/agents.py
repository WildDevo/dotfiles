"""Sessions and coding agents for tmux: sidebar, popup and jump key.

Agent states come from what the agents already publish, so nothing is hooked
into them and no screen is read:
  Claude Code  ~/.claude/sessions/<pid>.json (status, task name, timestamps)
  Codex        the terminal title (spinner = working, "Action Required")

Standard library only, and compatible with macOS's Python 3.9.
"""
import glob
import json
import os
import re
import select
import shlex
import signal
import subprocess
import sys
import termios
import time
import tty
import unicodedata

SEP = "\x1f"
PANE_FIELDS = [
    "pane_id", "pane_tty", "pane_pid", "pane_current_command", "pane_title",
    "pane_current_path", "pane_active", "pane_width", "session_id",
    "session_name", "session_attached", "session_windows", "window_id",
    "window_index", "window_name", "window_active", "window_panes",
    "window_width", "window_zoomed_flag", "@agents_seen", "@agents_codex",
    "@agents_sidebar_pane", "@agents_since",
]
SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
ORDER = ["waiting", "done", "working", "idle", "unknown"]

# Catppuccin Frappé
TEXT, SUBTEXT, OVERLAY, SURFACE = "c6d0f5", "a5adce", "737994", "414559"
BLUE, GREEN, RED, YELLOW = "8caaee", "a6d189", "e78284", "e5c890"
LOOK = {
    "waiting": ("?", RED), "done": ("✓", GREEN), "working": ("", YELLOW),
    "idle": ("○", OVERLAY), "unknown": ("·", OVERLAY),
}


def tmux(*args):
    """Run tmux; returns (succeeded, output or error text)."""
    done = subprocess.run(["tmux", *args], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return done.returncode == 0, (done.stdout if done.returncode == 0 else done.stderr).strip("\n")


def message(pane, text):
    tmux("display-message", "-t", pane, "tmux-agents: " + text.replace("#", "##"))


# ---- what is running -------------------------------------------------------

def list_panes():
    ok, out = tmux("list-panes", "-a", "-F", SEP.join("#{%s}" % f for f in PANE_FIELDS))
    panes = []
    for line in out.split("\n") if ok else []:
        values = line.split(SEP)
        if len(values) == len(PANE_FIELDS):
            panes.append(dict(zip(PANE_FIELDS, values)))
    return panes


def is_sidebar(pane):
    return pane["pane_id"] == pane["@agents_sidebar_pane"]


def on_screen(pane):
    return pane["session_attached"] != "0" and pane["window_active"] == "1"


_ttys = {}


def process_ttys(pids):
    """Map pid -> /dev/tty. Cached, because a process keeps its terminal."""
    missing = [p for p in pids if p not in _ttys]
    if missing:
        out = subprocess.run(["ps", "-o", "pid=,tty=", "-p", ",".join(map(str, missing))],
                             capture_output=True, text=True).stdout
        for line in out.splitlines():
            pid, name = line.split()
            _ttys[int(pid)] = "/dev/" + name
    return _ttys


def alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def claude_sessions():
    """Live interactive Claude sessions by terminal."""
    home = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    records = []
    for path in glob.glob(os.path.join(home, "sessions", "*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                record = json.load(f)
            if record.get("kind") == "interactive" and alive(int(record["pid"])):
                records.append(record)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue  # being rewritten, or a format this doesn't know
    ttys = process_ttys([int(r["pid"]) for r in records])
    found = {}
    for record in sorted(records, key=lambda r: r.get("startedAt") or 0):
        found.setdefault(ttys.get(int(record["pid"])), record)  # the outermost one owns the pane
    found.pop(None, None)
    return found


def claude_state(record):
    state = {"busy": "working", "waiting": "waiting", "idle": "idle"}.get(
        record.get("status"), "unknown")
    return state, int((record.get("statusUpdatedAt") or 0) / 1000)


def codex_state(title):
    if "Action Required" in title:
        return "waiting"
    if re.search("(^| )[%s]( |$)" % SPINNER, title):
        return "working"
    return "idle"


def codex_name(title, path):
    name = re.sub(r"\[ [!.] \]|Action Required|[%s]" % SPINNER, "", title).strip(" |·-")
    host = os.uname().nodename.split(".")[0]
    if not name or name.split(".")[0] == host:
        name = os.path.basename(path)
    return name


def find_agents(panes, sessions, now):
    agents = []
    for pane in panes:
        command = pane["pane_current_command"]
        record = sessions.get(pane["pane_tty"])
        # Claude renames its process to its version number in some releases
        if command == "claude" or (record and re.match(r"\d+\.\d+\.\d+$", command)):
            kind, reason, pid = "claude", "", None
            name = re.sub(r"^\W+", "", pane["pane_title"]) or "Claude"
            state, since = "unknown", 0
            if record:
                state, since = claude_state(record)
                name = record.get("name") or name
                reason, pid = record.get("waitingFor") or "", int(record["pid"])
        elif command.startswith("codex"):
            kind, reason, pid = "codex", "", None
            name = codex_name(pane["pane_title"], pane["pane_current_path"])
            state = codex_state(pane["pane_title"])
            # Codex gives no timestamps, so keep the last change on the pane
            last, _, stamp = pane["@agents_codex"].partition(":")
            if last == state and stamp.isdigit():
                since = int(stamp)
            else:
                since = now if last else 0
                tmux("set-option", "-pqt", pane["pane_id"], "@agents_codex", "%s:%d" % (state, since))
        else:
            continue
        seen = max(int(pane["@agents_seen"] or 0), int(pane["@agents_since"] or 0))
        looking = on_screen(pane) and pane["pane_active"] == "1"
        if state == "idle" and since > seen and not looking:
            state = "done"
        agents.append({"type": "agent", "id": pane["pane_id"], "pane": pane, "kind": kind,
                       "name": name, "state": state, "since": since, "reason": reason, "pid": pid})
    return agents


def snapshot():
    panes = list_panes()
    return panes, find_agents(panes, claude_sessions(), int(time.time()))


def by_urgency(agent):
    pane = agent["pane"]
    return (ORDER.index(agent["state"]), pane["session_name"], int(pane["window_index"]), pane["pane_id"])


def session_rows(panes):
    rows = {}
    for pane in panes:
        rows.setdefault(pane["session_id"], {
            "type": "session", "id": pane["session_id"], "name": pane["session_name"],
            "windows": pane["session_windows"]})
    return sorted(rows.values(), key=lambda r: r["name"])


def window_rows(panes):
    rows = {}
    for pane in panes:
        rows.setdefault(pane["window_id"], {
            "type": "window", "id": pane["window_id"], "name": pane["window_name"],
            "where": "%s:%s" % (pane["session_name"], pane["window_index"])})
    return list(rows.values())


def age(seconds):
    if seconds < 60:
        return "%ds" % max(0, seconds)
    if seconds < 3600:
        return "%dm" % (seconds // 60)
    if seconds < 86400:
        return "%dh" % (seconds // 3600)
    return "%dd" % (seconds // 86400)


# ---- commands bound to keys and hooks --------------------------------------

def sidebar_width():
    _, width = tmux("show-option", "-gqv", "@agents_sidebar_width")
    return width if width.isdigit() and int(width) >= 16 else "34"


def ensure(pane, focus=False):
    """Create the sidebar in pane's window unless it has one."""
    ok, info = tmux("display-message", "-p", "-t", pane, SEP.join(
        ["#{window_id}", "#{@agents_sidebar_pane}", "#{window_zoomed_flag}", "#{pane_current_path}",
         "#{window_width}"]))
    if not ok:
        return
    window, existing, zoomed, path, width = info.split(SEP)
    # Splitting would undo the zoom, and a narrow window has no room for it
    if existing or (not focus and (zoomed == "1" or int(width) < 80)):
        return
    command = "exec /usr/bin/python3 -I %s sidebar" % shlex.quote(os.path.abspath(__file__))
    ok, out = tmux("split-window", "-hbf", *([] if focus else ["-d"]), "-l", sidebar_width(),
                   "-t", pane, "-c", path, "-P", "-F", "#{pane_id}", command)
    if not ok:
        message(pane, out)
        return
    # Two hooks can race here; only the first sidebar registered stays
    if not tmux("set-option", "-wot", window, "@agents_sidebar_pane", out)[0]:
        tmux("kill-pane", "-t", out)


def close_sidebars():
    tmux("set-option", "-gu", "@agents_sidebar")
    sidebars = {}
    for pane in list_panes():
        if pane["@agents_sidebar_pane"]:
            sidebars[pane["window_id"]] = pane["@agents_sidebar_pane"]
    own = os.environ.get("TMUX_PANE")
    for window, pane in sorted(sidebars.items(), key=lambda item: item[1] == own):
        tmux("set-option", "-wut", window, "@agents_sidebar_pane")
        if pane != own:
            tmux("kill-pane", "-t", pane)


def toggle(pane):
    """Open the sidebar; focus it if it's open; close it if it's focused."""
    panes = list_panes()
    here = next((p for p in panes if p["pane_id"] == pane), None)
    if not here:
        return
    sidebar = here["@agents_sidebar_pane"]
    if sidebar == pane:
        close_sidebars()
        return
    tmux("set-option", "-g", "@agents_sidebar", "1")
    if any(p["pane_id"] == sidebar for p in panes):
        tmux("select-pane", "-t", sidebar)
        return
    if sidebar:  # it was closed by hand in this window
        tmux("set-option", "-wut", here["window_id"], "@agents_sidebar_pane")
    ensure(pane, focus=True)


def jump(pane):
    """Go to the agent that has needed you longest, then to finished ones."""
    _, agents = snapshot()
    ready = [a for a in agents if a["state"] in ("waiting", "done") and a["id"] != pane]
    if not ready:
        message(pane, "no agent needs you")
        return
    target = min(ready, key=lambda a: (ORDER.index(a["state"]), a["since"]))
    tmux("switch-client", "-t", target["id"])


# ---- drawing ---------------------------------------------------------------

def char_width(char):
    if unicodedata.combining(char) or unicodedata.category(char) in ("Cc", "Cf", "Mn"):
        return 0
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def fit(text, width):
    """Cut or pad text to exactly width columns, dropping control characters."""
    text = "".join(c for c in text if unicodedata.category(c) not in ("Cc", "Cf"))
    if sum(map(char_width, text)) > width:
        kept, used = "", 0
        for char in text:
            if used + char_width(char) > width - 1:
                break
            kept, used = kept + char, used + char_width(char)
        text = kept + "…" if width > 0 else ""
    return text + " " * (width - sum(map(char_width, text)))


def paint(text, colour, bold=False, bg=None):
    rgb = lambda c: ";".join(str(int(c[i:i + 2], 16)) for i in (0, 2, 4))
    codes = ("1;" if bold else "") + "38;2;" + rgb(colour) + (";48;2;" + rgb(bg) if bg else "")
    return "\x1b[%sm%s\x1b[0m" % (codes, text)


class UI:
    def __init__(self, popup, origin):
        self.popup = popup
        self.origin = origin  # popup: the pane it was opened from
        self.own = None if popup else os.environ.get("TMUX_PANE")
        self.rows, self.panes, self.lines = [], [], {}
        self.selected = None
        self.filter = ""
        self.prompt = None   # (label, text, callback)
        self.confirm = None  # (question, callback)
        self.note = ""
        self.top = 0
        self.visible = True
        self.help = False
        self.window_width = None
        self.running = True

    # data

    def home(self):
        """The pane the user is working in, for defaults like the folder."""
        wanted = self.origin
        if not self.popup:
            me = next((p for p in self.panes if p["pane_id"] == self.own), None)
            others = [p for p in self.panes if me and p["window_id"] == me["window_id"] and not is_sidebar(p)]
            return others[0] if others else me
        return next((p for p in self.panes if p["pane_id"] == wanted), None)

    def refresh(self):
        self.panes, agents = snapshot()
        if not self.popup:
            me = next((p for p in self.panes if p["pane_id"] == self.own), None)
            if me is None or me["window_panes"] == "1":
                self.running = False  # the last real pane closed, so let the window close
                return
            self.visible = on_screen(me) and (me["window_zoomed_flag"] == "0" or me["pane_active"] == "1")
            if self.visible and me["window_zoomed_flag"] == "0":
                # tmux scales every pane when the terminal is resized
                if self.window_width not in (None, me["window_width"]):
                    tmux("resize-pane", "-t", self.own, "-x", sidebar_width())
                self.window_width = me["window_width"]
        rows = session_rows(self.panes)
        if self.popup:
            rows += window_rows(self.panes)
        rows += sorted(agents, key=by_urgency)
        words = self.filter.lower().split()
        self.rows = [r for r in rows if all(w in self.haystack(r) for w in words)]
        if not any(self.key(r) == self.selected for r in self.rows):
            self.selected = self.key(self.rows[0]) if self.rows else None

    @staticmethod
    def key(row):
        return row["type"], row["id"]

    @staticmethod
    def haystack(row):
        extra = ""
        if row["type"] == "agent":
            extra = "%(session_name)s %(window_name)s" % row["pane"] + " " + row["kind"] + " " + row["state"]
        return ("%s %s %s %s" % (row["type"], row["name"], row.get("where", ""), extra)).lower()

    def current(self):
        return next((r for r in self.rows if self.key(r) == self.selected), None)

    # screen

    def draw(self):
        width, height = os.get_terminal_size()
        home = self.home()
        now, body, self.lines = time.time(), [], {}
        section = None
        titles = {"session": "SESSIONS", "window": "WINDOWS", "agent": "AGENTS"}
        for row in self.rows:
            if row["type"] != section:
                if section:
                    body.append((None, ""))
                section = row["type"]
                body.append((None, paint(fit(" " + titles[section], width), SUBTEXT, True)))
            for line in self.draw_row(row, width, home, now):
                body.append((row, line))
        if self.rows and section != "agent" and not self.filter:
            body += [(None, ""), (None, paint(fit(" No agents running", width), OVERLAY))]
        if not self.rows:
            body.append((None, paint(fit(" Nothing matches", width), OVERLAY)))

        footer = self.footer(width)
        room = max(1, height - len(footer))
        picked = [i for i, (row, _) in enumerate(body) if row and self.key(row) == self.selected]
        if picked:
            self.top = min(self.top, max(0, picked[0] - 1))
            self.top = max(self.top, picked[-1] - room + 1)
        self.top = max(0, min(self.top, len(body) - room))
        shown = body[self.top:self.top + room]
        self.lines = {i: row for i, (row, _) in enumerate(shown) if row}
        screen = [line for _, line in shown] + [""] * (room - len(shown)) + footer
        sys.stdout.write("\x1b[?2026h\x1b[H" + "\r\n".join(s + "\x1b[0m\x1b[K" for s in screen[:height])
                         + "\x1b[?2026l")
        sys.stdout.flush()

    def draw_row(self, row, width, home, now):
        picked = self.key(row) == self.selected
        bg = SURFACE if picked else None
        bar = paint("▌" if picked else " ", BLUE, bg=bg)
        here = False
        if home:
            here = row["id"] in (home["session_id"], home["window_id"], home["pane_id"])
        colour = BLUE if here else TEXT
        if row["type"] != "agent":
            tail = row["where"] if row["type"] == "window" else row["windows"]
            tail = " " + tail + " "
            return [bar + paint(fit(" " + row["name"], width - 1 - len(tail)), colour, here, bg)
                    + paint(tail, OVERLAY, bg=bg)]
        icon, shade = LOOK[row["state"]]
        icon = icon or SPINNER[int(now * 8) % len(SPINNER)]
        pane = row["pane"]
        status = row["reason"] or row["state"]
        if row["state"] in ("working", "waiting") and row["since"]:
            status += " " + age(int(now) - row["since"])
        where = "%s:%s" % (pane["session_name"], pane["window_index"])
        detail = " · ".join([status, where] + (["codex"] if row["kind"] == "codex" else []))
        return [
            bar + paint(" " + icon + " ", shade, True, bg)
            + paint(fit(row["name"], width - 4), colour, here or row["state"] == "waiting", bg),
            bar + paint(fit("   " + detail, width - 1), shade if row["state"] != "idle" else OVERLAY, bg=bg),
        ]

    def footer(self, width):
        if self.confirm:
            return [paint(fit(" " + self.confirm[0], width), RED, True), paint(fit(" y yes   any key no", width), SUBTEXT)]
        if self.prompt:
            label, text, _ = self.prompt
            room = max(1, width - 3)
            tail = text
            while sum(map(char_width, tail)) > room:
                tail = tail[1:]
            return [paint(fit(" " + label, width), BLUE, True), paint(fit(" " + tail + "█", width), TEXT)]
        if self.note:
            return [paint(fit(" " + self.note, width), YELLOW)]
        if self.help:
            keys = ["enter  open", "j k    move", "/      filter", "n      new session", "c      new agent",
                    "r      rename session", "x      end session or agent", "q      close"]
            return [paint(fit(" " + k, width), SUBTEXT) for k in keys]
        if self.filter:
            return [paint(fit(" /" + self.filter + "  (esc clears)", width), BLUE)]
        return [paint(fit(" ? keys", width), OVERLAY)]

    # actions

    def run(self, *args):
        ok, out = tmux(*args)
        if not ok:
            self.note = out or "tmux refused"
        return ok

    def go(self, target):
        if self.own:
            tmux("last-pane", "-t", self.own)  # so coming back doesn't land on the sidebar
        if self.run("switch-client", "-t", target) and self.popup:
            self.running = False

    def open(self):
        row = self.current()
        if not row:
            return
        target = row["id"]
        if row["type"] == "session":
            target += ":"  # its current window
        self.go(target)

    def new_session(self, text):
        home = self.home()
        name, _, folder = text.strip().partition(" ")
        folder = os.path.expanduser(folder.strip()) if folder.strip() else (home or {}).get("pane_current_path", "~")
        folder = os.path.expanduser(folder)
        if not name:
            return
        if not os.path.isdir(folder):
            self.note = "No folder " + folder
            return
        ok, out = tmux("new-session", "-d", "-P", "-F", "#{session_id}", "-s", name, "-c", folder)
        if ok:
            self.go(out + ":")
        else:
            self.note = out

    def new_agent(self, command):
        row, home = self.current(), self.home()
        if not command.strip() or not home:
            return
        session, folder = home["session_id"], home["pane_current_path"]
        if row and row["type"] == "session":
            session = row["id"]
            active = [p for p in self.panes if p["session_id"] == session and p["window_active"] == "1"
                      and not is_sidebar(p)]
            folder = active[0]["pane_current_path"] if active else folder
        ok, out = tmux("new-window", "-d", "-P", "-F", "#{pane_id}", "-t", session + ":", "-c", folder)
        if not ok:
            self.note = out
            return
        # Typed into a shell, so aliases work and the window outlives the agent
        tmux("send-keys", "-t", out, "-l", command.strip())
        tmux("send-keys", "-t", out, "Enter")
        self.go(out)

    def rename(self):
        row = self.current()
        if row and row["type"] == "session":
            self.prompt = ("Rename session", row["name"],
                           lambda text: text.strip() and self.run("rename-session", "-t", row["id"], text.strip()))
        else:
            self.note = "Select a session to rename"

    def end(self):
        row = self.current()
        if not row:
            return
        if row["type"] == "session":
            self.confirm = ("End %s (%s windows)?" % (row["name"], row["windows"]), lambda: self.end_session(row))
        elif row["type"] == "agent":
            self.confirm = ("Stop %s?" % row["name"], lambda: self.end_agent(row))
        else:
            self.note = "Select a session or an agent"

    def end_session(self, row):
        home = self.home()
        if home and home["session_id"] == row["id"]:
            others = [s for s in session_rows(self.panes) if s["id"] != row["id"]]
            if others:  # killing the session you're in would detach you
                tmux("switch-client", "-t", others[0]["id"] + ":")
        self.run("kill-session", "-t", row["id"])

    def end_agent(self, row):
        """SIGTERM the agent after checking it still owns that terminal."""
        tty_name = row["pane"]["pane_tty"].replace("/dev/", "", 1)
        out = subprocess.run(["ps", "-t", tty_name, "-o", "pid=,stat=,comm="], capture_output=True, text=True).stdout
        processes = [line.split(None, 2) for line in out.splitlines()]
        pids = [int(pid) for pid, stat, comm in processes
                if "+" in stat and (int(pid) == row["pid"] or os.path.basename(comm).startswith(row["kind"]))]
        if not pids:
            self.note = "It's no longer running there"
            return
        try:
            os.kill(row["pid"] if row["pid"] in pids else pids[0], signal.SIGTERM)
        except OSError as error:
            self.note = str(error)

    # input

    def key_pressed(self, key):
        self.note = ""
        if key == "F12":
            return
        if isinstance(key, tuple):
            self.mouse(*key)
        elif self.confirm:
            action, self.confirm = self.confirm[1], None
            if key == "y":
                action()
        elif self.prompt:
            self.edit_prompt(key)
        elif key in ("j", "Down", "k", "Up"):
            self.move(1 if key in ("j", "Down") else -1)
        elif key in ("g", "G"):
            if self.rows:
                self.selected = self.key(self.rows[0 if key == "g" else -1])
        elif key == "Enter":
            self.open()
        elif key == "/":
            self.prompt = ("Filter", self.filter, None)
        elif key == "n":
            self.prompt = ("New session: name [folder]", "", self.new_session)
        elif key == "c":
            self.prompt = ("New agent: command", "claude", self.new_agent)
        elif key == "r":
            self.rename()
        elif key == "x":
            self.end()
        elif key == "?":
            self.help = not self.help
        elif key == "Esc" and (self.filter or self.help):
            self.filter, self.help = "", False
        elif key == "q" or (key in ("Esc", "C-c") and self.popup):
            if not self.popup:
                close_sidebars()
            self.running = False

    def edit_prompt(self, key):
        label, text, action = self.prompt
        filtering = action is None
        if key in ("Up", "Down") and filtering:
            self.move(1 if key == "Down" else -1)
            return
        if key in ("Esc", "C-c"):
            self.prompt = None
            if filtering:
                self.filter = ""
            return
        if key == "Enter":
            self.prompt = None
            self.open() if filtering else action(text)
            return
        if key == "Backspace":
            text = text[:-1]
        elif key == "C-u":
            text = ""
        elif len(key) == 1 and key.isprintable():
            text += key
        self.prompt = (label, text, action)
        if filtering:
            self.filter = text

    def move(self, step):
        keys = [self.key(r) for r in self.rows]
        if keys:
            at = keys.index(self.selected) if self.selected in keys else 0
            self.selected = keys[max(0, min(len(keys) - 1, at + step))]

    def mouse(self, button, line, pressed):
        if button in (64, 65):
            self.move(1 if button == 65 else -1)
        elif button == 0 and pressed and line in self.lines and not (self.prompt or self.confirm):
            self.selected = self.key(self.lines[line])
            self.open()


NAMED = {"\r": "Enter", "\n": "Enter", "\x7f": "Backspace", "\x08": "Backspace", "\x03": "C-c", "\x15": "C-u",
         "\x1b[A": "Up", "\x1b[B": "Down", "\x1bOA": "Up", "\x1bOB": "Down", "\x1b[24~": "F12", "\x1b": "Esc"}
TOKEN = re.compile(r"\x1b\[<(\d+);(\d+);(\d+)([Mm])|\x1b\[[0-9;?]*[ -/]*[@-~]|\x1bO.|.", re.S)


def parse_keys(text):
    keys = []
    for match in TOKEN.finditer(text):
        token = match.group()
        if match.group(1):
            keys.append((int(match.group(1)), int(match.group(3)) - 1, match.group(4) == "M"))
        elif token in NAMED:
            keys.append(NAMED[token])
        elif len(token) == 1:
            keys.append(token)
    return keys


def run_ui(popup, origin=None):
    ui = UI(popup, origin)
    fd = sys.stdin.fileno()
    saved = termios.tcgetattr(fd)
    resized = []
    signal.signal(signal.SIGWINCH, lambda *_: resized.append(1))
    try:
        tty.setraw(fd)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l\x1b[?1000h\x1b[?1006h")
        ui.refresh()
        fresh = time.time()
        while ui.running:
            if ui.visible:
                ui.draw()
            # Hidden sidebars sleep until focus.sh sends F12; the long timeout
            # only catches a window whose other panes have all closed
            busy = any(r["type"] == "agent" and r["state"] == "working" for r in ui.rows)
            wait = (0.125 if busy else 1.0) if ui.visible else 30.0
            try:
                ready = select.select([fd], [], [], wait)[0]
            except InterruptedError:
                ready = []
            acted = bool(ready)
            if ready:
                data = os.read(fd, 4096)
                if not data:
                    break
                for key in parse_keys(data.decode("utf-8", "ignore")):
                    ui.key_pressed(key)
                    if not ui.running:
                        break
            if ui.running and (acted or resized or not ui.visible or time.time() - fresh >= 1):
                resized.clear()
                ui.refresh()
                fresh = time.time()
    finally:
        sys.stdout.write("\x1b[?1006l\x1b[?1000l\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def main(args):
    command, pane = (args + ["", ""])[:2]
    if command == "sidebar":
        run_ui(False)
    elif command == "popup":
        run_ui(True, pane)
    elif command == "toggle":
        toggle(pane)
    elif command == "ensure":
        ensure(pane)
    elif command == "jump":
        jump(pane)
    elif command == "list":
        for agent in sorted(snapshot()[1], key=by_urgency):
            print("\t".join([agent["id"], agent["kind"], agent["state"], agent["name"]]))
    else:
        sys.exit("usage: agents.py sidebar | popup | toggle | ensure | jump <pane> | list")


if __name__ == "__main__":
    main(sys.argv[1:])
