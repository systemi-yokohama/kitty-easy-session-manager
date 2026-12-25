## ADDED Requirements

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
