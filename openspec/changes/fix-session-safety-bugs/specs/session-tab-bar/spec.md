# Spec Delta

## MODIFIED Requirements

### Requirement: Session block
The first item of the tab bar SHALL be a block with a session icon and a session name. The name SHALL be the active session name, or else the session of the first tab, or else `no session`. The block SHALL NOT take more than half of the tab bar's width; a longer name SHALL be cut and end with `…`.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

#### Scenario: Inside a session
- **WHEN** the active session is `config`
- **THEN** the block reads `config` and is followed by the session's tabs

#### Scenario: Session-less tab
- **WHEN** the active tab belongs to no session, including right after picking `[No Session]` from a session
- **THEN** the block reads `no session`

#### Scenario: Long session name
- **WHEN** the active session's name is wider than the tab bar
- **THEN** the name is cut with `…` and the session's tabs are still shown after the block
