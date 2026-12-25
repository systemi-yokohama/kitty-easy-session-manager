# Spec Delta

## MODIFIED Requirements

### Requirement: Notifications are macOS-only
Save notifications SHALL be delivered through macOS notifications. On other platforms the save itself SHALL still happen, but no notification is guaranteed. A notification that cannot be shown SHALL NOT make a save fail and SHALL NOT keep kitty from quitting.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

#### Scenario: Save on macOS
- **WHEN** a save completes on macOS
- **THEN** a notification titled `Kitty` is shown

#### Scenario: Notifications are unavailable
- **WHEN** the program that shows notifications cannot be started and the user quits kitty
- **THEN** the loaded sessions are saved and kitty quits

### Requirement: Sessions with spaces in the name are saved
Saving SHALL write each loaded session to `<name>.kitty-session` using exactly that session's tabs, also when the name contains spaces or characters that are special in regular expressions, or starts with `-`. Sessions whose names differ only in the kind of space SHALL NOT be mixed.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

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
