# Proposal

## Why

An audit on 2026-12-25 reproduced several defects in an isolated kitty 0.47.4 that lose a session's contents, leave closed-looking sessions running, or keep kitty from quitting. ESM is used daily, so these are fixed together.

## What Changes

Each item was reproduced: with the code at `c1eb9cc`, or, for the history and the concurrent save, which other defects hid there, with only that fix removed.

- Deleting or renaming a session with a running program closes its tabs. Today kitty asks a second question in another window and the old tabs stay open.
- Deleting closes a session's tab also when it holds a window that belongs to no session. Today the tab stays.
- After deleting the current session the user lands in the most recently active session that is still open. Today a previously deleted session in kitty's history can stop the search.
- Renaming or creating with the name of a session that is open without a file is refused. Today the rename drops the renamed session's snapshot at the next save.
- A save that happens while a delete or rename is in progress no longer brings the old file back.
- Renaming `test` to `Test` works. Today it is refused as "already exists" on macOS.
- If kitty's remote control reports an error, delete and rename change nothing and show it. Today the session is treated as not open and its file is removed.
- Names that start with `-` are saved. Today saving fails, which also blocks quitting. Names with `$` can be opened. Names that differ only in the kind of space are no longer mixed. Names ending in `.session` or `.kitty_session` are refused, because kitty shortens them.
- A notification that cannot be shown no longer blocks quitting.
- The picker sorts without regard to case and lists only files with a name.
- Names with parentheses can be opened. Today kitty does not find the session.
- A long session name no longer pushes every tab out of the tab bar.
- An end-to-end test suite that drives an isolated, hidden kitty is added to the repository.

`[No Session]` creating no tab was also reproduced. It violates the still open change `no-session-creates-tab`, so it is fixed there and not specified again here.

## Capabilities

### New Capabilities
<!-- None. -->

### Modified Capabilities
- `session-switcher`: "Session listing", "Create a session", "Rename a session", "Delete a session", "Session names".
- `session-persistence`: "Notifications are macOS-only", "Sessions with spaces in the name are saved".
- `session-tab-bar`: "Session block" limits the block's width.

## Impact

- `src/sessions.rs`, `watcher.py`, `tab_bar.py`, `README.md`, new `tests/`.
- No new dependencies. Existing session files keep working.
- Builds on `no-session-creates-tab` and `fix-switcher-flow-and-errors`, which are archived first.
