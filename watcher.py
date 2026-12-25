import subprocess
import sys
from pathlib import Path
from typing import Any

from kittens.tui.handler import result_handler
from kitty.boss import Boss
from kitty.fast_data_types import add_timer
from kitty.window import Window

sessions_dir = Path.home() / ".config" / "kitty" / "sessions"
MESSAGE_SECONDS = 3.0


def session_match(session_name: str) -> str:
    # Write special characters as code points: kitty splits match expressions at spaces, quotes
    # and parentheses, and \s would match any kind of space.
    def escape(char: str) -> str:
        if char.isalnum() or char == "_":
            return char
        code = ord(char)
        if code <= 0xFF:
            return f"\\x{code:02x}"
        return f"\\u{code:04x}" if code <= 0xFFFF else f"\\U{code:08x}"

    return f"session:^{''.join(map(escape, session_name))}$"


def applescript_string(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def notify(message: str) -> None:
    script = (
        f"display notification {applescript_string(message)} "
        f"with title {applescript_string('Kitty')}"
    )
    try:
        subprocess.Popen(["osascript", "-e", script])
    except OSError as err:
        # Not being able to notify must neither fail a save nor keep kitty from quitting.
        print(f"Could not show a notification: {err}", file=sys.stderr)


def show_in_tab_bar(boss: Boss, message: str) -> None:
    """Show a message at the right end of the tab bar for a moment; tab_bar.py draws it.

    Unlike a notification it is seen while macOS is in Do Not Disturb.
    """

    def redraw() -> None:
        for manager in boss.all_tab_managers:
            manager.mark_tab_bar_dirty()

    def clear(timer_id: int | None) -> None:
        # A later message has its own timer.
        if getattr(boss, "esm_message_timer", None) == timer:
            boss.esm_message = None
            redraw()

    try:
        timer = add_timer(clear, MESSAGE_SECONDS, False)
        boss.esm_message, boss.esm_message_timer = message, timer
        redraw()
    except Exception as err:
        # Like a notification, this must neither fail a save nor keep kitty from quitting.
        print(f"Could not show a message in the tab bar: {err}", file=sys.stderr)


def report_failure(boss: Boss, err: Exception) -> None:
    show_in_tab_bar(boss, f"✗ Save failed: {err}")
    notify(f"Failed to save kitty sessions: {err}")


def save_session(boss: Boss, session_name: str) -> None:
    boss.save_as_session(
        f"--match={session_match(session_name)}",
        "--save-only",
        "--use-foreground-process",
        # Absolute, so that a name starting with "-" is not taken for an option.
        str(sessions_dir / f"{session_name}.kitty-session"),
    )


def save_all_sessions(boss: Boss) -> int:
    saved = 0

    for session_name in sorted(set(boss.all_loaded_session_names)):
        if not session_name:
            continue

        save_session(boss, session_name)
        saved += 1

    return saved


def save_all_sessions_with_notification(boss: Boss) -> None:
    saved = save_all_sessions(boss)
    plural = "s" if saved != 1 else ""
    show_in_tab_bar(
        boss, f"✓ Saved {saved} session{plural}" if saved else "No sessions to save"
    )
    notify(f"Saved {saved} kitty session{plural}")


def session_less_tabs(boss: Boss, window_id: int) -> list[Any]:
    """The tabs without a session in the OS window of the given window: those in its tab bar."""
    tab = boss.window_id_map[window_id].tabref()
    if tab.created_in_session_name:
        raise ValueError(f"This tab already belongs to '{tab.created_in_session_name}'.")
    return [t for t in tab.tab_manager_ref() if not t.created_in_session_name]


def save_tabs_as_session(boss: Boss, window_id: int, name: str) -> None:
    """Turn the session-less tabs into the session `name` without restarting anything.

    kitty has no command for this. It tells sessions apart by the name kept on tabs and windows.
    """
    from kitty.session import append_to_session_history, seen_session_paths

    path = sessions_dir / f"{name}.kitty-session"
    if path.exists():
        raise ValueError(f"Session '{name}' already exists.")
    tabs = session_less_tabs(boss, window_id)
    # The picker's own window (window_id) stays outside, so that it is not saved.
    windows = [w for t in tabs for w in t if w.id != window_id]
    changed = tabs + [w for w in windows if not w.created_in_session_name]
    try:
        # Saving selects by session, so the names come first.
        for item in changed:
            item.created_in_session_name = name
        save_session(boss, name)
        if not path.exists():
            raise OSError(f"kitty did not write '{path}'.")
    except Exception:
        for item in changed:
            item.created_in_session_name = ""
        raise
    # What kitty does when it opens a session file.
    seen_session_paths[name] = str(path)
    append_to_session_history(name)
    show_in_tab_bar(boss, f"✓ Saved as {name}")


def on_quit(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    # if before window close confirmation, return
    # https://sw.kovidgoyal.net/kitty/launch/#watching-launched-windows
    if data.get("confirmed") is False:
        return

    try:
        save_all_sessions_with_notification(boss)
    except Exception as err:
        data["aborted"] = True
        report_failure(boss, err)


def main(args: list[str]) -> str:
    return ""


@result_handler(no_ui=True)
def handle_result(
    args: list[str], answer: str, target_window_id: int, boss: Boss
) -> None:
    # Run by the switcher, which shows the errors raised here.
    match args[1:]:
        case ["check-session-less", window_id]:
            session_less_tabs(boss, int(window_id))
            return
        case ["save-tabs-as-session", window_id, name]:
            save_tabs_as_session(boss, int(window_id), name)
            return

    try:
        save_all_sessions_with_notification(boss)
    except Exception as err:
        report_failure(boss, err)
