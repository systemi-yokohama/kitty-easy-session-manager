## ADDED Requirements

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
