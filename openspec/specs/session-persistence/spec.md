# session-persistence Specification

## Purpose
The watcher saves the state of loaded kitty sessions to session files so they can be restored later, either on demand or when kitty quits.

## Requirements

### Requirement: Save on demand
Triggering the save key (`cmd+s` in the recommended config) SHALL save every loaded session that has a name to `~/.config/kitty/sessions/<name>.kitty-session`, recording working directories and foreground processes, and SHALL show a notification `Saved N kitty session(s)` where N is the number of sessions saved. Despite the action's name (`save-active-session-with-notification`), all loaded sessions are saved, not only the active one.

_Verification: verified in a kitty 0.48.2 test instance (2026-09-21) by invoking the save action: both loaded sessions' files were rewritten. The notification text and count were checked in a kitty 0.47.4 test instance (2026-12-25) by recording the call to `osascript`; the notification on screen and the `cmd+s` key press remain manual checks._

#### Scenario: Two sessions loaded
- **WHEN** the `config` and `docker` sessions are loaded and the user presses `cmd+s`
- **THEN** `config.kitty-session` and `docker.kitty-session` are rewritten and the notification reads `Saved 2 kitty sessions`

#### Scenario: Only session-less tabs
- **WHEN** no named session is loaded and the user presses `cmd+s`
- **THEN** no session file is written and the notification reads `Saved 0 kitty sessions`

### Requirement: Save on quit
When kitty quits and the quit has been confirmed, the watcher SHALL save all loaded named sessions the same way as the save key. If saving fails, the quit SHALL be aborted and a notification `Failed to save kitty sessions: <reason>` SHALL be shown. Before the quit is confirmed, nothing SHALL be saved.

#### Scenario: Quit with loaded sessions
- **WHEN** the user quits kitty with `docker` loaded and confirms the quit
- **THEN** `docker.kitty-session` is rewritten and kitty quits

#### Scenario: Quit not yet confirmed
- **WHEN** kitty shows its quit confirmation and the user has not answered yet
- **THEN** no session file is written

### Requirement: Session-less tabs are not saved
Tabs that belong to no session SHALL NOT be written to any session file.

#### Scenario: Startup tabs on quit
- **WHEN** the user quits kitty with only the tabs kitty opened at startup
- **THEN** no session file is created for them

### Requirement: Notifications are macOS-only
Save notifications SHALL be delivered through macOS notifications. On other platforms the save itself SHALL still happen, but no notification is guaranteed. A notification that cannot be shown SHALL NOT make a save fail and SHALL NOT keep kitty from quitting.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Save on macOS
- **WHEN** a save completes on macOS
- **THEN** a notification titled `Kitty` is shown

#### Scenario: Notifications are unavailable
- **WHEN** the program that shows notifications cannot be started and the user quits kitty
- **THEN** the loaded sessions are saved and kitty quits

### Requirement: Sessions with spaces in the name are saved
Saving SHALL write each loaded session to `<name>.kitty-session` using exactly that session's tabs, also when the name contains spaces or characters that are special in regular expressions, or starts with `-`. Sessions whose names differ only in the kind of space SHALL NOT be mixed.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Name with a space
- **WHEN** the session `my project` is loaded and the user presses `cmd+s`
- **THEN** `my project.kitty-session` is rewritten with the tabs of `my project` only

#### Scenario: Similar names
- **WHEN** sessions `test` and `test2` are loaded and the user presses `cmd+s`
- **THEN** `test.kitty-session` contains only the tabs of `test`, and `test2.kitty-session` only those of `test2`

#### Scenario: Name that looks like an option
- **WHEN** a session named `-x` is loaded and the user presses `cmd+s` or quits kitty
- **THEN** `-x.kitty-session` is rewritten and the quit is not blocked

#### Scenario: Names that differ only in the kind of space
- **WHEN** `a b` (with an ASCII space) and `a　b` (with a full-width space) are both loaded and the user presses `cmd+s`
- **THEN** each file contains only the tabs of its own session

### Requirement: Save result in the tab bar
After a save, the right end of the tab bar SHALL show the result for about three seconds, also when the tabs need the space: `✓ Saved N session(s)` where N is the number of sessions saved, `No sessions to save` when no named session is loaded, or `✗ Save failed: <reason>`, cut with `…` at half of the tab bar's width. The session button SHALL return afterwards. This SHALL NOT depend on macOS notifications, which are hidden while a Focus such as Do Not Disturb is on. A result that cannot be shown SHALL NOT make a save fail and SHALL NOT keep kitty from quitting.

_Verification: every scenario is run by `tests/e2e/run.py` in a hidden, isolated kitty 0.47.4. That a Focus hides the notification was read from the macOS notification log on 2026-12-25._

#### Scenario: Result of a save
- **WHEN** two sessions are loaded and the user presses `cmd+s`
- **THEN** the tab bar ends with `✓ Saved 2 sessions`, and with the session button a few seconds later

#### Scenario: Nothing to save
- **WHEN** no named session is loaded and the user presses `cmd+s`
- **THEN** the tab bar ends with `No sessions to save`

#### Scenario: The save fails
- **WHEN** the session files cannot be written and the user presses `cmd+s`
- **THEN** the tab bar shows `✗ Save failed:` and the beginning of the reason

#### Scenario: The tab bar is full
- **WHEN** the tabs fill the tab bar and the user presses `cmd+s`
- **THEN** the result is shown over the tabs
