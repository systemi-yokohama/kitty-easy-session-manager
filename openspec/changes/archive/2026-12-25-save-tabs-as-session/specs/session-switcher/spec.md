## ADDED Requirements

### Requirement: Save tabs as a session
`Ctrl-s` in a tab that belongs to no session SHALL prompt for a session name and turn all session-less tabs of the current OS window into a session with that name, in place: running programs SHALL keep running and scrollback SHALL be kept. The session SHALL be saved to `<name>.kitty-session`, the picker SHALL exit, and the tab bar SHALL show the new name. Tabs of other sessions and of other OS windows SHALL NOT change. From then on the session SHALL behave like any other session.

An empty name SHALL change nothing silently. A name that `Ctrl-n` would refuse SHALL be refused with the same reason. When the current tab already belongs to a session, the switcher SHALL say to which one, without asking for a name. If saving fails, the tabs SHALL stay session-less and the reason SHALL be shown. In all those cases the picker SHALL be shown again.

_Verification: every scenario is run by `tests/e2e/run.py` in a hidden, isolated kitty 0.47.4._

#### Scenario: Keep the current work
- **WHEN** two session-less tabs are open, one of them running a program, and the user presses `Ctrl-s` and enters `work`
- **THEN** both tabs belong to `work`, the program was not restarted, the scrollback is kept, `work.kitty-session` contains both tabs, the tab bar shows `work`, and the picker is closed

#### Scenario: The new session is an ordinary session
- **WHEN** the user saved tabs as `work`, switches to `docker` and then picks `work`
- **THEN** the same tabs are shown again and none is added, and a new tab opened there belongs to `work`

#### Scenario: Other tabs stay as they are
- **WHEN** `docker` and a second OS window with a session-less tab are open and the user saves the tabs of the first OS window as `work`
- **THEN** the tab in the second OS window still belongs to no session and `docker` is unchanged

#### Scenario: Already in a session
- **WHEN** the user presses `Ctrl-s` in a tab of `docker`
- **THEN** the switcher says that the tab already belongs to `docker`, nothing is changed and the picker is shown again

#### Scenario: The name cannot be used
- **WHEN** the user presses `Ctrl-s` and enters an empty name, an existing name or an invalid name
- **THEN** the tabs stay session-less, existing files are unchanged, the reason is shown unless the name is empty, and the picker is shown again

#### Scenario: The tabs cannot be saved
- **WHEN** the session file cannot be written
- **THEN** the reason is shown, the tabs stay session-less and the picker is shown again
