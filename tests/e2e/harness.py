"""Drive a throwaway kitty for the end-to-end tests.

The instance is isolated from the user's own kitty: its own HOME, its own remote-control socket,
no inherited KITTY_* variables, and no visible window (`--start-as=hidden`). Every remote command
names the socket explicitly, and only the process started here is ever stopped.
"""

from __future__ import annotations

import atexit
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any, Callable

KITTY_DIR = Path(os.environ.get("KITTY_BIN_DIR", "/Applications/kitty.app/Contents/MacOS"))

# Same settings as the README. The tests cannot press the keys, but the tab bar names them.
CONFIG = """
allow_remote_control yes
watcher {repo}/watcher.py
tab_bar_filter session:.
tab_bar_style custom
tab_powerline_style round
tab_bar_min_tabs 1
update_check_interval 0
macos_hide_from_tasks yes
shell /bin/zsh
map cmd+s kitten {repo}/watcher.py save-active-session-with-notification
map cmd+shift+s launch --type=overlay --allow-remote-control {repo}/target/release/kitty-esm-switcher
"""

# The optional shortcut line, as in the README.
HINTS_CONFIG = """
window_title_bar bottom
window_title_bar_min_windows 1
window_title_bar_align left
window_title_template "{custom}"
"""

# A hidden window is never rendered, so draw the tab bar on demand with kitty's own code (which
# applies `tab_bar_filter` and calls the custom draw_tab) and read back the resulting cells.
TAB_BAR_KITTEN = """
from kittens.tui.handler import result_handler
def main(args): return ""
@result_handler(no_ui=True)
def handle_result(args, answer, target_window_id, boss):
    tm = boss.active_tab_manager
    tm.tab_bar.layout()
    tm.tab_bar.update(tm.tab_bar_data)
    with open(args[1], "w") as f:
        f.write(str(tm.tab_bar.screen.line(0)))
"""

# Pass a click in the given cell of the tab bar to the function kitty calls for mouse events.
CLICK_KITTEN = """
from kittens.tui.handler import result_handler
def main(args): return ""
@result_handler(no_ui=True)
def handle_result(args, answer, target_window_id, boss):
    tm = boss.active_tab_manager
    x = tm.tab_bar.window_geometry.left + (int(args[1]) + 0.5) * tm.tab_bar.cell_width
    for action in (1, 0):  # press, release
        boss.handle_tab_bar_mouse(tm.os_window_id, x, 5, 0, 0, action)
"""

# Render the title bar of every window in the active tab with kitty's own code.
TITLE_BAR_KITTEN = """
from kittens.tui.handler import result_handler
def main(args): return ""
@result_handler(no_ui=True)
def handle_result(args, answer, target_window_id, boss):
    from kitty.fast_data_types import cell_size_for_window
    from kitty.window_title_bar import WindowTitleBarScreen, WindowTitleData
    tab, lines = boss.active_tab, []
    for w in tab:
        cw, ch = cell_size_for_window(w.os_window_id)
        bar = WindowTitleBarScreen(w.os_window_id, cw, ch)
        bar.layout(w.geometry)
        bar.render(WindowTitleData("title " + str(w.id), w is tab.active_window, w.id, tab.id), "")
        lines.append(str(bar.screen.line(0)))
    with open(args[1], "w") as f:
        f.write("\\n".join(lines))
"""


def wait(condition: Callable[[], Any], timeout: float = 20.0) -> Any:
    deadline = time.time() + timeout
    while True:
        value = condition()
        if value or time.time() > deadline:
            return value
        time.sleep(0.05)


class Kitty:
    def __init__(
        self,
        repo: Path,
        sessions: dict[str, str] | None = None,
        config: str = "",
        startup: str | None = None,
        columns: int = 120,
        hints: bool = False,
        path: str = "/usr/bin:/bin:/usr/sbin:/sbin",
    ) -> None:
        self.repo = repo
        self.home = Path(tempfile.mkdtemp(prefix="esm-", dir="/private/tmp"))
        self.conf = self.home / ".config/kitty"
        self.sessions = self.conf / "sessions"
        self.conf.mkdir(parents=True)
        if sessions is not None:
            self.sessions.mkdir()
            for name, content in sessions.items():
                (self.sessions / name).write_text(content)
        self.bin = self.home / "bin"
        self.bin.mkdir()
        self.notifications = self.home / "notifications.log"
        self.tab_bar_log = self.home / "tab_bar.log"
        self.script("osascript", f'printf "%s\\n" "$*" >> "{self.notifications}"')
        fzf = shutil.which("fzf")
        assert fzf, "fzf is required"
        (self.bin / "fzf").symlink_to(fzf)
        # On macOS kitty starts shells through login(1), which sets HOME back to the real one. zsh
        # takes its files, including the history, from ZDOTDIR, so set HOME again from there.
        (self.home / ".zshenv").write_text(f"export HOME='{self.home}'\n")
        (self.home / ".zshrc").write_text(f"PS1='$ '\nPATH='{self.bin}:{KITTY_DIR}:{path}'\n")
        (self.conf / "tab_bar.py").symlink_to(repo / "tab_bar.py")
        self.tab_bar_kitten = self.home / "dump_tab_bar.py"
        self.tab_bar_kitten.write_text(TAB_BAR_KITTEN)
        self.click_kitten = self.home / "click.py"
        self.click_kitten.write_text(CLICK_KITTEN)
        self.title_bar_kitten = self.home / "dump_title_bars.py"
        self.title_bar_kitten.write_text(TITLE_BAR_KITTEN)
        text = CONFIG.format(repo=repo) + (HINTS_CONFIG if hints else "") + config
        if hints:
            (self.conf / "window_title_bar.py").symlink_to(
                repo / "extras/shortcut-hints/window_title_bar.py"
            )
        if startup is not None:
            startup_file = self.conf / "startup.kitty-session"
            startup_file.write_text(startup)
            text += f"\nstartup_session {startup_file}\n"
        (self.conf / "kitty.conf").write_text(text)
        self.socket = f"unix:{self.home}/kitty.sock"
        self.env = {
            "HOME": str(self.home),
            "ZDOTDIR": str(self.home),
            "PATH": f"{self.bin}:{KITTY_DIR}:{path}",
            "LANG": "en_US.UTF-8",
            "SHELL": "/bin/zsh",
            "USER": "esm-test",
            "TERM": "xterm-256color",
            "TMPDIR": str(self.home),
            # Tell the current row apart from the others when reading the screen.
            "FZF_DEFAULT_OPTS": "--pointer='>' --gutter=' '",
        }
        self.log = open(self.home / "kitty.log", "w")
        self.process = subprocess.Popen(
            [
                str(KITTY_DIR / "kitty"),
                "--start-as=hidden",
                f"--listen-on={self.socket}",
                "-o", "remember_window_size=no",
                "-o", f"initial_window_width={columns}c",
                "-o", "initial_window_height=60c",
            ],
            env=self.env,
            cwd=self.home,
            stdin=subprocess.DEVNULL,
            stdout=self.log,
            stderr=self.log,
        )
        # `with` calls __exit__ only after __init__ succeeded, so stop the process here on failure,
        # and at exit in case the run is interrupted.
        atexit.register(self.stop)
        try:
            ready = wait(lambda: self.rc("ls", check=False).returncode == 0, 60)
            assert ready, f"kitty did not start: {(self.home / 'kitty.log').read_text()}"
            assert wait(lambda: self.windows()[0]["at_prompt"], 60), "the shell did not start"
        except BaseException:
            self.stop()
            raise

    # ── plumbing ──────────────────────────────────────────────────────────────
    def __enter__(self) -> "Kitty":
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    def stop(self) -> None:
        atexit.unregister(self.stop)
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.log.close()
        if self.sessions.exists():
            self.sessions.chmod(0o755)
        # A shell may still write its history while it exits.
        for _ in range(20):
            shutil.rmtree(self.home, ignore_errors=True)
            if not self.home.exists():
                break
            time.sleep(0.1)

    def script(self, name: str, body: str) -> None:
        path = self.bin / name
        path.unlink(missing_ok=True)
        path.write_text(f"#!/bin/bash\n{body}\n")
        path.chmod(0o755)

    def wrap_kitten(self, pattern: str, action: str) -> None:
        """Make `kitten` run `action` when its arguments contain `pattern`."""
        self.script(
            "kitten",
            f'case "$*" in *{pattern}*) {action};; esac\nexec "{KITTY_DIR}/kitten" "$@"',
        )

    def rc(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
        result = subprocess.run(
            [str(KITTY_DIR / "kitten"), "@", "--to", self.socket, *args],
            env=self.env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=20,
        )
        if check and result.returncode:
            raise AssertionError(f"kitten @ {args}: {result.stderr}")
        return result

    def action(self, *args: str) -> None:
        self.rc("action", *args)

    # ── state ─────────────────────────────────────────────────────────────────
    def tabs(self) -> list[dict[str, Any]]:
        result = self.rc("ls", check=False)
        if result.returncode:
            return []
        return [t for osw in json.loads(result.stdout) for t in osw["tabs"]]

    def windows(self) -> list[dict[str, Any]]:
        return [w for t in self.tabs() for w in t["windows"]]

    def match_tabs(self, expr: str) -> list[int]:
        result = self.rc("ls", "--match-tab", expr, check=False)
        if result.returncode:
            return []
        return [t["id"] for osw in json.loads(result.stdout) for t in osw["tabs"]]

    def active_tab(self) -> dict[str, Any]:
        return next(t for t in self.tabs() if t["is_active"])

    def session_tabs(self, name: str) -> list[int]:
        """Ids of the tabs holding a window of session `name` ("" for session-less tabs)."""
        return [
            t["id"]
            for t in self.tabs()
            if any(w["session_name"] == name and not is_picker(w) for w in t["windows"])
        ]

    def current_session(self) -> str:
        windows = [w for w in self.active_tab()["windows"] if not is_picker(w)]
        return windows[0]["session_name"] if windows else "?"

    def files(self) -> list[str]:
        return sorted(p.name for p in self.sessions.iterdir()) if self.sessions.exists() else []

    def read(self, name: str) -> str:
        return (self.sessions / f"{name}.kitty-session").read_text()

    def directory(self) -> str:
        """Current directory of the program in the active tab."""
        processes = self.active_tab()["windows"][0]["foreground_processes"]
        return processes[0]["cwd"] if processes else ""

    def tab_bar(self) -> str:
        self.tab_bar_log.unlink(missing_ok=True)
        self.action("kitten", str(self.tab_bar_kitten), str(self.tab_bar_log))
        assert wait(self.tab_bar_log.exists), "the tab bar was not drawn"
        return self.tab_bar_log.read_text().rstrip()

    def click(self, column: int) -> None:
        self.action("kitten", str(self.click_kitten), str(column))

    def title_bars(self) -> list[str]:
        log = self.home / "title_bars.log"
        log.unlink(missing_ok=True)
        self.action("kitten", str(self.title_bar_kitten), str(log))
        assert wait(lambda: log.exists() and log.read_text()), "the title bars were not drawn"
        return [line.strip() for line in log.read_text().splitlines()]

    def notified(self) -> list[str]:
        if not self.notifications.exists():
            return []
        return self.notifications.read_text().splitlines()

    # ── input ─────────────────────────────────────────────────────────────────
    def goto(self, name: str) -> None:
        path = self.sessions / f"{name}.kitty-session"
        self.action("goto_session", f"'{path}'")
        assert wait(lambda: self.current_session() == name), f"setup: could not open {name}"

    def run(self, command: str) -> None:
        """Run a command in the active window's shell."""
        window = next(w for w in self.active_tab()["windows"] if w["is_active"])
        wait(lambda: any(w["id"] == window["id"] and w["at_prompt"] for w in self.windows()))
        self.rc("send-text", "--match", f"id:{window['id']}", command + "\r")

    def save(self) -> None:
        """What the cmd+s mapping runs."""
        self.action("kitten", f"{self.repo}/watcher.py", "save-active-session-with-notification")

    def picker(self, wait_for: str = "Sessions>", prefix: tuple[str, ...] = ()) -> "Picker":
        """What the cmd+shift+s mapping runs."""
        before = {w["id"] for w in self.windows()}
        self.action(
            "launch", "--type=overlay", "--allow-remote-control", *prefix,
            f"{self.repo}/target/release/kitty-esm-switcher",
        )
        new = wait(lambda: [w["id"] for w in self.windows() if w["id"] not in before])
        assert new, "the picker did not open"
        picker = Picker(self, new[0])
        picker.expect(wait_for)
        return picker


def is_picker(window: dict[str, Any]) -> bool:
    return any("kitty-esm-switcher" in part for part in window["cmdline"])


class Picker:
    def __init__(self, kitty: Kitty, window: int) -> None:
        self.kitty = kitty
        self.window = window

    def text(self) -> str:
        result = self.kitty.rc("get-text", "--match", f"id:{self.window}", check=False)
        # Undo line wrapping so messages can be compared as written.
        return result.stdout if result.returncode == 0 else ""

    def flat(self) -> str:
        return self.text().replace("\n", "")

    def expect(self, text: str) -> str:
        found = wait(lambda: text in self.flat())
        assert found, f"expected {text!r} in the picker, got:\n{self.text()}"
        return self.flat()

    def key(self, *keys: str) -> None:
        self.kitty.rc("send-key", "--match", f"id:{self.window}", *keys)

    def type(self, text: str) -> None:
        self.kitty.rc("send-text", "--match", f"id:{self.window}", "--", text.replace("\\", "\\\\"))

    def enter(self, text: str = "") -> None:
        self.type(text + "\r")

    def select(self, name: str) -> None:
        """Move the cursor to an exact entry (typing would fuzzy-match similar names)."""
        entries = self.entries()
        assert name in entries, f"{name!r} is not listed: {entries}"
        for _ in range(entries.index(name)):
            self.key("down")
        assert wait(lambda: self.cursor() == name), f"cursor is on {self.cursor()!r}, not {name!r}"

    def _rows(self) -> list[str]:
        rows = [line.strip().strip("│").rstrip() for line in self.text().splitlines()]
        start = next((i for i, r in enumerate(rows) if "enter:open" in r), None)
        if start is None:
            return []
        rows = rows[start + 1:]
        end = next((i for i, r in enumerate(rows) if r.lstrip().startswith("╰")), len(rows))
        return [r for r in rows[:end] if r.strip(" ─")]

    def entries(self) -> list[str]:
        return [r.strip().lstrip(">").strip() for r in self._rows()]

    def cursor(self) -> str:
        for row in self._rows():
            if row.strip().startswith(">"):
                return row.strip().lstrip(">").strip()
        return ""

    def alive(self) -> bool:
        return any(w["id"] == self.window for w in self.kitty.windows())

    def expect_closed(self) -> None:
        assert wait(lambda: not self.alive()), f"the picker is still open:\n{self.text()}"

    def expect_list(self) -> list[str]:
        """The picker shows its list again (a prompt left on screen above it is fine)."""
        assert wait(lambda: bool(self.cursor())), f"no list shown:\n{self.text()}"
        return self.entries()
