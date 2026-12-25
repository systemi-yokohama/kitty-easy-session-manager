import os
import runpy
import sys
from typing import Any

from kitty.fast_data_types import (
    GLFW_MOUSE_BUTTON_LEFT,
    GLFW_PRESS,
    GLFW_RELEASE,
    Screen,
    get_boss,
    get_options,
    wcswidth,
)
from kitty.tab_bar import (
    DrawData,
    ExtraData,
    TabBarData,
    as_rgb,
    draw_tab_with_powerline,
)

SESSION_ICON = ""

# Tab titles: "new tab" while only the shell is running, the app name otherwise.
DEFAULT_TITLE = "new tab"
MAX_TITLE_CELLS = 20  # max display width of a tab title
ELLIPSIS = "…"

# This file is linked into the kitty config directory; the rest is next to the real one.
_repo = os.path.dirname(os.path.realpath(__file__))
SWITCHER = os.path.join(_repo, "target", "release", "kitty-esm-switcher")
_shortcut = runpy.run_path(os.path.join(_repo, "shortcuts.py"))["shortcut"]

_SHELLS = {"sh", "bash", "zsh", "fish", "dash", "ksh", "csh", "tcsh", "nu", "elvish"}
_SHELLS.add(os.path.basename(os.environ.get("SHELL", "")))


def _truncate(text: str, max_cells: int) -> str:
    if wcswidth(text) <= max_cells:
        return text
    out = ""
    for ch in text:
        if wcswidth(out + ch + ELLIPSIS) > max_cells:
            break
        out += ch
    return out + ELLIPSIS


def _foreground_app(tab_id: int) -> str:
    """Name of the program running in the tab's active window ("" if it is the shell)."""
    try:
        child = get_boss().tab_for_id(tab_id).active_window.child
        # Helpers an app spawns (e.g. claude -> `caffeinate`) share its foreground
        # process group, so pick the group leader (pid == pgid) rather than any member.
        procs = child.foreground_processes
        try:
            pgid = os.tcgetpgrp(child.child_fd)
        except OSError:
            pgid = None
        # Fall back to the oldest process (children get higher pids than their parent).
        proc = next((p for p in procs if p["pid"] == pgid), None) or min(
            procs, key=lambda p: p["pid"]
        )
        cmdline = proc["cmdline"]
        # Login shells show up as "-zsh".
        name = os.path.basename(cmdline[0]).lstrip("-") if cmdline else ""
    except Exception:
        return ""
    return "" if name in _SHELLS else name


def display_title(tab: TabBarData) -> str:
    # A title set explicitly (set_tab_title, `new_tab <name>` in a session) wins.
    try:
        explicit = get_boss().tab_for_id(tab.tab_id).name
    except Exception:
        explicit = ""
    title = explicit or _foreground_app(tab.tab_id) or DEFAULT_TITLE
    return _truncate(title, MAX_TITLE_CELLS)


def _buttons() -> dict[int, int]:
    """First column of the session button in each tab bar that shows it, by the id of its screen.

    Kept on kitty's Boss, because kitty can load this file more than once.
    """
    boss = get_boss()
    if not hasattr(boss, "esm_buttons"):
        boss.esm_buttons = {}
    return boss.esm_buttons


def _draw_right(screen: Screen, draw_data: DrawData, tab: TabBarData, text: str) -> None:
    """Draw text at the right end, in the colors of the session block."""
    inactive = tab._replace(is_active=False)
    block, on_block = as_rgb(draw_data.tab_fg(inactive)), as_rgb(draw_data.tab_bg(inactive))
    screen.cursor.x = screen.columns - wcswidth(text) - 1
    screen.cursor.bold = screen.cursor.italic = False
    screen.cursor.bg, screen.cursor.fg = 0, block
    screen.draw("\ue0b6")
    screen.cursor.bg, screen.cursor.fg = block, on_block
    screen.draw(text)


def _draw_right_end(
    draw_data: DrawData, screen: Screen, tab: TabBarData, end: int, is_last: bool
) -> None:
    """Draw the result of a save or else the session button.

    kitty erases what is right of the cursor after the last tab, so the cursor stays at the end
    of the line then.
    """
    _buttons().pop(id(screen), None)
    if screen.lines != 1 or get_options().tab_bar_align != "left":
        return
    # Set by watcher.py. It is drawn with every tab, over the tabs if there is no room, because
    # the last tab is not drawn when the tab bar is full. kitty then puts " …" in the last cells.
    if message := getattr(get_boss(), "esm_message", None):
        text = _truncate(f" {message}", max(1, screen.columns // 2)) + "  "
        _draw_right(screen, draw_data, tab, text)
    elif is_last:
        keys = _shortcut("kitty-esm-switcher")
        text = f" Sessions {''.join(keys)} " if keys else " Sessions "
        start = screen.columns - wcswidth(text) - 1
        if end >= start:
            return
        _draw_right(screen, draw_data, tab, text)
        _buttons()[id(screen)] = start
    if not is_last:
        screen.cursor.x = end


def _handle_mouse(
    original: Any, manager: Any, x: float, y: float, button: int, modifiers: int, action: int
) -> None:
    """Open the switcher on a click on the session button; pass on everything else."""
    if button == GLFW_MOUSE_BUTTON_LEFT:
        bar = manager.tab_bar
        start = _buttons().get(id(bar.screen))
        column = (x - bar.window_geometry.left) // bar.cell_width
        on_button = start is not None and column >= start
        if action == GLFW_PRESS:
            manager.esm_button_pressed = on_button
            if on_button:
                return
        elif action == GLFW_RELEASE and getattr(manager, "esm_button_pressed", False):
            manager.esm_button_pressed = False
            if on_button:
                get_boss().launch("--type=overlay", "--allow-remote-control", SWITCHER)
            return
    original(manager, x, y, button, modifiers, action)


def _install_mouse_handler() -> None:
    # kitty has no public way to react to clicks in a custom tab bar. Without this the button only
    # shows the shortcut.
    try:
        from kitty.tabs import TabManager

        # kitty runs this file again when the config is reloaded; always wrap its own handler.
        current = TabManager.handle_tab_bar_mouse
        original = getattr(current, "esm_original", current)

        def handle_tab_bar_mouse(self: Any, *args: Any) -> None:
            _handle_mouse(original, self, *args)

        handle_tab_bar_mouse.esm_original = original  # type: ignore[attr-defined]
        TabManager.handle_tab_bar_mouse = handle_tab_bar_mouse
    except Exception as err:
        print(f"The session button cannot be clicked: {err}", file=sys.stderr)


_install_mouse_handler()


def draw_tab(
    draw_data: DrawData,
    screen: Screen,
    tab: TabBarData,
    before: int,
    max_tab_length: int,
    index: int,
    is_last: bool,
    extra_data: ExtraData,
) -> int:
    end = _draw_tab(
        draw_data, screen, tab, before, max_tab_length, index, is_last, extra_data
    )
    if not extra_data.for_layout:
        _draw_right_end(draw_data, screen, tab, end, is_last)
    return end


def _draw_tab(
    draw_data: DrawData,
    screen: Screen,
    tab: TabBarData,
    before: int,
    max_tab_length: int,
    index: int,
    is_last: bool,
    extra_data: ExtraData,
) -> int:
    tab = tab._replace(title=display_title(tab))

    if index == 1:
        session_name = tab.active_session_name or tab.session_name or "no session"
        # Keep at least half of the bar for the tabs. The block adds 4 cells to its title.
        session_title = _truncate(
            f"{SESSION_ICON} {session_name}", max(1, screen.columns // 2 - 4)
        )

        session_tab = tab._replace(
            title=session_title,
            is_active=False,
            tab_id=-1,
        )

        # ── Force inactive cursor colors for the session block ────────────────
        # TabBar.update() already set screen.cursor.bg/fg to active colors
        # before calling us (when the first tab is focused).
        # draw_tab_with_powerline reads screen.cursor.bg as its tab_bg, so we
        # must override it here — session_tab.is_active=False alone is not enough.
        # screen.cursor.bg = as_rgb(draw_data.tab_bg(session_tab))
        # screen.cursor.fg = as_rgb(draw_data.tab_fg(session_tab))
        # screen.cursor.bold = screen.cursor.italic = False
        screen.cursor.bg = as_rgb(draw_data.tab_fg(session_tab))
        screen.cursor.fg = as_rgb(draw_data.tab_bg(session_tab))
        screen.cursor.bold = screen.cursor.italic = False

        session_ed = ExtraData()
        session_ed.prev_tab = None
        session_ed.next_tab = tab
        session_ed.for_layout = extra_data.for_layout

        session_max = wcswidth(session_title) + 4
        session_end = draw_tab_with_powerline(
            draw_data,
            screen,
            session_tab,
            before,
            session_max,
            index,
            False,
            session_ed,
        )

        # ── Restore correct cursor colors for the actual first tab ────────────
        screen.cursor.bg = as_rgb(draw_data.tab_bg(tab))
        screen.cursor.fg = as_rgb(draw_data.tab_fg(tab))
        opts = get_options()
        screen.cursor.bold, screen.cursor.italic = (
            opts.active_tab_font_style
            if tab.is_active
            else opts.inactive_tab_font_style
        )

        actual_ed = ExtraData()
        actual_ed.prev_tab = session_tab
        actual_ed.next_tab = extra_data.next_tab
        actual_ed.for_layout = extra_data.for_layout

        remaining = max(1, before + max_tab_length - session_end)
        return draw_tab_with_powerline(
            draw_data,
            screen,
            tab,
            session_end,
            remaining,
            index,
            is_last,
            actual_ed,
        )

    return draw_tab_with_powerline(
        draw_data,
        screen,
        tab,
        before,
        max_tab_length,
        index,
        is_last,
        extra_data,
    )
