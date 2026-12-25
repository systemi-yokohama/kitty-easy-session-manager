# session-tab-bar Specification

## Purpose
The custom tab bar shows which session the user is in and only the tabs of that session, with short, readable tab titles.

## Requirements

### Requirement: Tabs are filtered by session
With `tab_bar_filter session:.`, the tab bar SHALL show only the tabs that belong to the same session as the active tab. When the active tab belongs to no session, the tab bar SHALL show only the tabs that belong to no session. The recommended configuration SHALL NOT use `session:~`, because it also shows the tabs of the most recently loaded session.

_Verification: verified by screenshot in a kitty 0.48.2 test instance (2026-09-21) with `session:.`: inside `config` only the `config` tabs were shown; after `[No Session]` only the session-less tab was shown. The problem with `session:~` was observed by the user in their own kitty (recorded in their `kitty.conf` comment); not re-run._

#### Scenario: Switching sessions
- **WHEN** the user has tabs in `config` and `docker` and switches to `docker`
- **THEN** the tab bar shows only the `docker` tabs

#### Scenario: Session-less tabs are hidden inside a session
- **WHEN** the user started with a session-less tab and switches to `docker`
- **THEN** the session-less tab is not shown in the tab bar

#### Scenario: Back to session-less tabs
- **WHEN** the user picks `[No Session]` in the switcher
- **THEN** the tab bar shows only the session-less tabs and no tab of `docker`

### Requirement: Session block
The first item of the tab bar SHALL be a block with a session icon and a session name. The name SHALL be the active session name, or else the session of the first tab, or else `no session`. The block SHALL NOT take more than half of the tab bar's width; a longer name SHALL be cut and end with `…`.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Inside a session
- **WHEN** the active session is `config`
- **THEN** the block reads `config` and is followed by the session's tabs

#### Scenario: Session-less tab
- **WHEN** the active tab belongs to no session, including right after picking `[No Session]` from a session
- **THEN** the block reads `no session`

#### Scenario: Long session name
- **WHEN** the active session's name is wider than the tab bar
- **THEN** the name is cut with `…` and the session's tabs are still shown after the block

### Requirement: Tab titles
Each tab title SHALL be, in order of preference: the title set explicitly for the tab; the name of the program running in the foreground of the tab's active window; `new tab` when only the shell is running. Titles wider than 20 cells SHALL be truncated with a trailing `…`.

#### Scenario: Explicit title wins
- **WHEN** a tab was given the title `logs` and runs `htop`
- **THEN** the tab shows `logs`

#### Scenario: Foreground program
- **WHEN** a tab without an explicit title runs `nvim`
- **THEN** the tab shows `nvim`

#### Scenario: Idle shell
- **WHEN** a tab without an explicit title only runs `zsh`
- **THEN** the tab shows `new tab`

#### Scenario: Long title
- **WHEN** the resolved title is wider than 20 cells
- **THEN** it is cut and ends with `…`

### Requirement: Session button
The tab bar SHALL show a button at its right end that reads `Sessions` followed by the shortcut mapped to the switcher, in the form `⌘⇧S`. Clicking it with the left mouse button SHALL open the switcher. When no shortcut is mapped, only `Sessions` SHALL be shown. When the tabs need the space, the button SHALL NOT be shown. Clicks outside the button SHALL behave as without it.

_Verification: every scenario is run by `tests/e2e/run.py` in a hidden, isolated kitty 0.47.4, which passes the clicks to kitty's own handler; a click with a real mouse is a manual check. The button is a customization that kitty does not document; the code of 0.48.2 was read for the same behavior but not run._

#### Scenario: The button names the shortcut
- **WHEN** the switcher is mapped to `cmd+shift+s`
- **THEN** the tab bar ends with `Sessions ⌘⇧S`

#### Scenario: No shortcut is mapped
- **WHEN** no key is mapped to the switcher
- **THEN** the tab bar ends with `Sessions`

#### Scenario: Clicking the button
- **WHEN** the user clicks the button
- **THEN** the switcher opens over the current window

#### Scenario: Clicking a tab
- **WHEN** the user clicks another tab while the button is shown
- **THEN** that tab becomes active and the switcher does not open

#### Scenario: No room for the button
- **WHEN** the tabs reach into the place of the button
- **THEN** the button is not shown and a click there does not open the switcher
