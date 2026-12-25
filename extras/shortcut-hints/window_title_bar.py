"""Optional: a line with basic tab shortcuts at the bottom of the window. See the README."""

import os
import runpy
from typing import Any

from kitty.fast_data_types import get_boss, get_options, wcswidth

_repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
shortcut = runpy.run_path(os.path.join(_repo, "shortcuts.py"))["shortcut"]

SEPARATOR = "   "


def hints() -> list[str]:
    def one(label: str, *actions: str) -> list[str]:
        keys = shortcut(*actions)
        return [f"{label} {''.join(keys)}"] if keys else []

    previous, following = shortcut("previous_tab"), shortcut("next_tab")
    if previous and following and previous[0] == following[0]:
        move = [f"Prev / next tab {previous[0]}{previous[1]} {following[1]}"]
    else:
        move = one("Prev tab", "previous_tab") + one("Next tab", "next_tab")
    return [
        *one("Rename tab", "set_tab_title"),
        *move,
        *one("New tab", "new_tab", "new_tab_with_cwd"),
        *one("Save sessions", "save-active-session-with-notification"),
    ]


def fit(items: list[str], columns: int) -> str:
    text = ""
    for item in items:
        longer = f"{text}{SEPARATOR if text else ' '}{item}"
        if wcswidth(longer) > columns:
            break
        text = longer
    return text


def draw_window_title(data: Any) -> str:
    options = get_options()
    columns = get_boss().window_id_map[data.window_id].screen.columns
    text = fit(hints(), columns) if data.is_active else f" {data.title}"
    # Fill the line, so that it has the window's background instead of the active tab's color.
    text += " " * max(0, columns - wcswidth(text))

    def rgb(color: Any) -> str:
        return f"{color.red}:{color.green}:{color.blue}"

    colors = f"38:2:{rgb(options.inactive_tab_foreground)};48:2:{rgb(options.background)}"
    return f"\x1b[{colors}m{text}\x1b[39;49m"
