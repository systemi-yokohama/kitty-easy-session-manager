# Design

## Context
kitty 0.47 and 0.48 draw a custom tab bar through `draw_tab`, but have no supported way to add a button: a click right of the tabs does nothing, and a double click there opens a tab. macOS notifications depend on permissions and on Focus modes, which kitty cannot see.

## Decisions
- **Drawing in `draw_tab`.** The button is drawn with the last tab, right-aligned, and the cursor is left at the end of the line because kitty erases what follows it. If the tabs need the space, the button is left out. Only a one-row, left-aligned tab bar gets it.
- **Clicks by wrapping `TabManager.handle_tab_bar_mouse`.** This is not a public API. If it is missing or fails, the button is still a reminder of the shortcut, and tabs keep working. A click counts when both press and release are on the button, so dragging a tab is not disturbed. The alternative, a `menu_map` entry in the macOS menu bar, is supported but does not make the switcher visible in the window.
- **Save result in the tab bar.** `watcher.py` puts the text on kitty's `Boss` object, marks the tab bars for redrawing, and removes the text with a timer. It is drawn over the tabs if necessary, because it is short-lived and must be seen. An error while showing it neither fails a save nor keeps kitty from quitting.
- **Hints as a separate extra.** Tab shortcuts are kitty's, not the session manager's. kitty has one tab bar per OS window, so the bottom line uses the window title bar (`window_title_bar.py`). It is not enabled unless configured. It takes one row, and with split windows each has its own; only the active one shows the hints.
- **Shortcuts from the options.** `shortcuts.py` looks up the key for an action in kitty's options, preferring `cmd`. Without a mapping the button shows only `Sessions`, and a hint is left out.

## Risks
- A new kitty version can change the mouse handler. The end-to-end tests call it through `Boss.handle_tab_bar_mouse`, as kitty does, and will fail then.
- The tests cannot use a real mouse or look at colors; those are manual checks.
