# Design

## Context

See `proposal.md` for the defects. The switcher asks kitty for state with `kitten @ ls --match-tab` and acts with `kitten @ action`. Facts checked in an isolated kitty 0.47.4 on 2026-12-25 and in kitty's source for that version:

- When no tab matches, `--match-tab` falls back to matching windows. The picker's own overlay belongs to no session, so `session:^$` always matched the picker's tab.
- The `close_session` action asks for confirmation when a program is running (`confirm_os_window_close`, default `-1`). `kitten @ close-window` does not.
- Arguments of `kitten @ action` are expanded like shell variables; `$$` gives a literal `$`.
- `save_as_session` parses a file name starting with `-` as an option.
- kitty strips a `.session`, `.kitty-session` or `.kitty_session` ending twice when it opens a file.

## Goals / Non-Goals

**Goals:**
- No step loses a session's contents or leaves its tabs behind.
- Every scenario in the specs is checked by a repeatable end-to-end run.

**Non-Goals:**
- Platforms other than macOS, install scripts, new keys.
- kitty's own `focus_tab` index: kitty 0.47.4 and 0.48.2 save the tab's position in the whole OS window, not in the session, so a restored session can focus the wrong tab. This is reported, not worked around.

## Decisions

### Match session-less tabs without the window fallback
Use `session:^$ and not window_id:0`. `window_id` exists only for tabs and no window has id 0, so the tab search is unchanged and the window fallback fails with a known message that is read as "no match". The same applies to "a tab elsewhere". Alternative: parse the JSON of `ls`. Rejected: it needs a JSON dependency and does not contain a tab's session.

The new session-less tab is created with `--source-window=state:overlay_parent --add-to-session=!`, so it starts in the directory of the tab below the picker and never joins its session.

### Tell "no match" from "error"
The state query returns yes, no or an error, based on the exit code and message. Delete and rename stop on an error. Alternative: keep treating errors as "not open". Rejected: it removes the file of an open session.

### Close with remote control instead of `close_session`
Close the session's windows with `close-window`, wait until none is left, remove the old file if a save brought it back, and finally close tabs that still carry the session's name. The last step can close the picker's own tab, so nothing may follow it. When only the case of a name changed, old and new are the same file, which must not be removed.

### Walk back through kitty's history
Try `goto_session -1`, `-2` and so on for a small fixed number of steps until the user has left the session, then fall back to a session-less tab, then to any other tab. kitty offers no way to read its history.

### Escape names by code point
Write every character that is not a letter, digit or `_` as `\xHH`, `\uHHHH` or `\UHHHHHHHH` in match expressions, in Rust and Python alike. This keeps the expression one token and matches exactly one name. Alternative: keep `\s` for spaces. Rejected: it matches every kind of space.

### Pass absolute paths when saving
An absolute path never looks like an option, so `--base-dir` is no longer needed.

### Limit the session block to half of the tab bar
Alternative: share the width with the first tab's title. Rejected: it changes how ordinary bars look.

### End-to-end tests drive a hidden kitty
`kitty --start-as=hidden` with its own `HOME` and socket, keys sent with `kitten @ send-key` and `send-text`, and `osascript` replaced by a recorder. A hidden window is not drawn, so the tab bar is drawn on demand by a test kitten that calls kitty's own code and reads the cells back. The run compares its scenario list with the specs and fails if one is missing. The real `cmd+s` and `cmd+shift+s` key presses cannot be sent this way and stay a manual check.

## Risks / Trade-offs

- [A session with a running program is closed without a second question] → the picker's own prompt already says that the tabs will be closed.
- [Matching depends on kitty's error text] → an unknown text is treated as an error, which changes nothing and is shown.
- [Several OS windows cannot be checked in a hidden kitty] → listed as unverified.

## Migration Plan

Rebuild the binary and restart kitty. Rollback is reverting the commit. A session whose name ends in `.session` can still be deleted or renamed.
