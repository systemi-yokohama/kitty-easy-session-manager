# Add a session button and save feedback

## Why
A first-time user cannot see how to open the session switcher: only the key mapping in `kitty.conf` tells. Basic tab shortcuts are not shown anywhere either. And after `cmd+s` the user cannot tell whether anything was saved: macOS hides the notification while a Focus such as Do Not Disturb is on, which was the case on the user's machine (2026-12-25, read from the macOS notification log).

## What Changes
- The right end of the tab bar shows a button `Sessions ⌘⇧S`. Clicking it opens the switcher.
- After a save, the same place shows the result for three seconds, for example `✓ Saved 2 sessions`. The macOS notification stays.
- An optional extra, kept apart from the session manager, shows basic tab shortcuts in a line at the bottom of the window.
- The shortcuts shown are read from the user's key mappings.

## Capabilities

### New Capabilities
- `shortcut-hints`: the optional line with basic shortcuts

### Modified Capabilities
- `session-tab-bar`: the button and the place for messages
- `session-persistence`: the result of a save is shown in the tab bar

## Impact
`tab_bar.py`, `watcher.py`, new `shortcuts.py` and `extras/shortcut-hints/window_title_bar.py`, tests, README. The button needs no new configuration; the hints need a link and four lines in `kitty.conf`.
