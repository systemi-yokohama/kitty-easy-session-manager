# shortcut-hints Specification

## Purpose
An optional line at the bottom of the window that reminds the user of kitty's basic tab shortcuts. It is separate from the session manager and off unless configured.

## Requirements

### Requirement: Shortcut line
When the user links `extras/shortcut-hints/window_title_bar.py` into the kitty config directory and adds the settings from the README, the bottom line of the active window SHALL show the shortcuts for renaming a tab, going to the previous and next tab, opening a tab and saving the sessions. The shortcuts SHALL be the ones mapped in the user's kitty; an action without a shortcut SHALL be left out. Hints that do not fit SHALL be left out from the end. Other visible windows SHALL show their title instead. Without that configuration nothing SHALL be shown.

_Verification: every scenario is run by `tests/e2e/run.py` in a hidden, isolated kitty 0.47.4._

#### Scenario: Default shortcuts
- **WHEN** the line is enabled and `cmd+s` is mapped to saving
- **THEN** it reads `Rename tab ⌘⇧I`, `Prev / next tab ⌘⇧[ ]`, `New tab ⌘T` and `Save sessions ⌘S`

#### Scenario: A remapped and an unmapped action
- **WHEN** renaming a tab is mapped to `cmd+e` and `cmd+s` is not mapped to saving
- **THEN** the line shows `Rename tab ⌘E` and no hint for saving

#### Scenario: Narrow window
- **WHEN** the window is too narrow for all hints
- **THEN** the first hints are shown in full and the others are left out

#### Scenario: Split windows
- **WHEN** a tab shows two windows
- **THEN** the active one shows the hints and the other its title
