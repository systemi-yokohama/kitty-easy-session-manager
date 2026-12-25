import subprocess
import sys
from pathlib import Path
from typing import Any

from kittens.tui.handler import result_handler
from kitty.boss import Boss
from kitty.window import Window

sessions_dir = Path.home() / ".config" / "kitty" / "sessions"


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
    notify(f"Saved {saved} kitty session{'s' if saved != 1 else ''}")


def on_quit(boss: Boss, window: Window, data: dict[str, Any]) -> None:
    # if before window close confirmation, return
    # https://sw.kovidgoyal.net/kitty/launch/#watching-launched-windows
    if data.get("confirmed") is False:
        return

    try:
        save_all_sessions_with_notification(boss)
    except Exception as err:
        data["aborted"] = True
        notify(f"Failed to save kitty sessions: {err}")


def main(args: list[str]) -> str:
    return ""


@result_handler(no_ui=True)
def handle_result(
    args: list[str], answer: str, target_window_id: int, boss: Boss
) -> None:
    try:
        save_all_sessions_with_notification(boss)
    except Exception as err:
        notify(f"Failed to save kitty sessions: {err}")
