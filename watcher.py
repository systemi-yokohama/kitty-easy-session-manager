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


def save_all_sessions(boss: Boss) -> int:
    saved = 0

    for session_name in sorted(set(boss.all_loaded_session_names)):
        if not session_name:
            continue

        boss.save_as_session(
            f"--match={session_match(session_name)}",
            "--save-only",
            "--use-foreground-process",
            # Absolute, so that a name starting with "-" is not taken for an option.
            str(sessions_dir / f"{session_name}.kitty-session"),
        )
        saved += 1

    return saved


def save_all_sessions_with_notification(boss: Boss) -> None:
    saved = save_all_sessions(boss)
    plural = "s" if saved != 1 else ""
    show_in_tab_bar(
        boss, f"✓ Saved {saved} session{plural}" if saved else "No sessions to save"
    )
    notify(f"Saved {saved} kitty session{plural}")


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
    try:
        save_all_sessions_with_notification(boss)
    except Exception as err:
        report_failure(boss, err)
