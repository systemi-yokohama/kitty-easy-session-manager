# session-switcher Specification

## Purpose
The session switcher is an fzf picker, opened in a kitty overlay, that lets the user list, open, create, rename and delete saved kitty sessions, and jump back to tabs that belong to no session.

## Requirements

### Requirement: Session listing
The picker SHALL list `[No Session]` first, followed by every `<name>.kitty-session` file in `~/.config/kitty/sessions`, shown as `<name>` without the extension and sorted alphabetically without regard to upper and lower case. Files with any other extension, directories, and a file with nothing before the extension SHALL NOT be listed.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Saved sessions are listed
- **WHEN** the sessions directory contains `docker.kitty-session`, `config.kitty-session` and `notes.txt`
- **THEN** the picker shows `[No Session]`, `config`, `docker` in that order and does not show `notes`

#### Scenario: Mixed case
- **WHEN** the sessions directory contains `Zed.kitty-session`, `apple.kitty-session` and `Blog.kitty-session`
- **THEN** the picker shows `[No Session]`, `apple`, `Blog`, `Zed` in that order

#### Scenario: Entries that are not sessions
- **WHEN** the sessions directory contains a directory `old.kitty-session` and a file named `.kitty-session`
- **THEN** neither is listed

### Requirement: Open a session
Pressing Enter on a session name SHALL switch kitty to that session, using the session file in the sessions directory, and close the picker. The switcher SHALL confirm from kitty's state that the user is in that session. If not, it SHALL show why and keep the picker open.

#### Scenario: Open a saved session
- **WHEN** the user presses Enter on `docker`
- **THEN** kitty switches to the `docker` session and the picker closes

#### Scenario: The switch does not happen
- **WHEN** the user presses Enter on `docker` and kitty does not end up in that session
- **THEN** the switcher shows that the session could not be opened, waits for Enter and keeps the picker open

### Requirement: Return to session-less tabs
Pressing Enter on `[No Session]` SHALL focus a tab that does not belong to any session and close the picker. If no such tab exists, the switcher SHALL first create one, a new tab running the default shell that belongs to no session and starts in the working directory of the tab the user is in, and focus it. It SHALL NOT create another one when a session-less tab already exists. If the tab cannot be created or focused, the switcher SHALL tell the user why and keep the picker open. `Ctrl-r` and `Ctrl-d` on `[No Session]` SHALL do nothing and the picker SHALL stay open.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Go back to the startup tab
- **WHEN** the user started kitty without a session, switched to `docker`, and presses Enter on `[No Session]`
- **THEN** kitty focuses a tab that belongs to no session and the picker closes

#### Scenario: The session-less tab was closed
- **WHEN** the user closed the startup tab, is in `docker`, and presses Enter on `[No Session]`
- **THEN** a new shell tab that belongs to no session is created in the current working directory, focused, and the picker closes

#### Scenario: A session-less tab already exists
- **WHEN** a session-less tab exists and the user presses Enter on `[No Session]` twice, from different sessions
- **THEN** both times the same session-less tab is focused and no additional tab is created

#### Scenario: Creation fails
- **WHEN** kitty refuses to create the tab
- **THEN** the switcher shows the reason, waits for Enter and keeps the picker open

#### Scenario: Rename is ignored on the pseudo entry
- **WHEN** the user presses `Ctrl-r` on `[No Session]`
- **THEN** no prompt appears, nothing changes and the picker is shown again

### Requirement: Create a session
`Ctrl-n` SHALL prompt for a session name and, if the name is valid, non-empty and no session file with that name exists, create `<name>.kitty-session` containing one tab with one shell and switch kitty to it. After a successful switch the picker SHALL exit. An empty name SHALL create nothing silently; an invalid name, an existing name, or the name of a session that is open without a file in the sessions directory SHALL create nothing and overwrite nothing and SHALL say why. In all those cases the picker SHALL be shown again. If the session file is created but the switch does not happen, the switcher SHALL say so and keep the picker open.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Create a new session
- **WHEN** the user presses `Ctrl-n` and enters `blog`
- **THEN** `blog.kitty-session` is created with one tab running the default shell, kitty switches to `blog`, and the picker exits, leaving no picker behind in the previous tab

#### Scenario: Name already taken
- **WHEN** the user presses `Ctrl-n` and enters the name of an existing session
- **THEN** the existing file is left unchanged, the switcher says the name is taken and the picker is shown again

#### Scenario: Empty name
- **WHEN** the user presses `Ctrl-n` and submits an empty name
- **THEN** nothing is created and the picker is shown again

#### Scenario: Created but not opened
- **WHEN** the file is created but kitty does not end up in the new session
- **THEN** the switcher says the session was created but could not be opened, waits for Enter and keeps the picker open

#### Scenario: Name of an open session without a file
- **WHEN** a session `startup` is open from a file outside the sessions directory and the user presses `Ctrl-n` and enters `startup`
- **THEN** nothing is created, the switcher says a session with that name is open, and the picker is shown again

### Requirement: Rename a session
`Ctrl-r` on a session SHALL prompt for a new name. An empty name, the current name, a name that already exists, the name of another session that is open, or a name that is not valid under the session name rules SHALL change nothing, and the reason SHALL be shown for the last three cases. A new name that differs from the current one only in upper and lower case SHALL be accepted, also on a file system that ignores case. Sessions SHALL be selected by their exact name: renaming `test` SHALL NOT affect `test2`.

If the session has no open tabs, only its file SHALL be renamed to `<new>.kitty-session`; nothing SHALL be opened and the picker SHALL be shown again.

If the session has open tabs, the switcher SHALL first warn that its tabs will be closed and re-opened from a saved snapshot, that running programs are started again and scrollback is lost, and ask for confirmation with a `[y/N]` prompt. On `y` or `Y` it SHALL: save a snapshot of that session to its file; rename the file; open the session under the new name and switch to it; and only when the renamed session is open, close the tabs of the old session, without a further confirmation even when programs are running in them. The old session's file SHALL NOT reappear, also when sessions are saved while the rename is in progress. Afterwards the picker SHALL exit. If saving the snapshot, renaming the file or opening the renamed session fails, the switcher SHALL keep the old session and its file, undo any file rename, and tell the user. If kitty cannot be asked whether the session is open, nothing SHALL be changed and the user SHALL be told why. Any other answer SHALL change nothing.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Rename to a free name
- **WHEN** the user presses `Ctrl-r` on `test`, which has no open tabs, and enters `scratch`
- **THEN** `test.kitty-session` no longer exists, `scratch.kitty-session` exists, kitty stays where it was and the picker is shown again

#### Scenario: Rename to an existing name
- **WHEN** the user presses `Ctrl-r` on `test` and enters `docker`, which exists
- **THEN** both files are unchanged and the switcher says the name is taken

#### Scenario: Rename an open session
- **WHEN** the user presses `Ctrl-r` on `test`, which has open tabs, enters `scratch` and answers `y` to the warning
- **THEN** `test.kitty-session` no longer exists, `scratch.kitty-session` holds the snapshot, kitty is in the `scratch` session, `test`'s original tabs are closed and the picker has exited

#### Scenario: Similar names are not mixed up
- **WHEN** sessions `test` and `test2` are both open and the user renames `test` to `scratch`
- **THEN** `scratch.kitty-session` contains only `test`'s tabs and `test2`'s tabs stay open and untouched

#### Scenario: Warning is declined
- **WHEN** the user presses `Ctrl-r` on an open session, enters a free name and answers `n`
- **THEN** nothing changes and the session's tabs stay open

#### Scenario: Reopening fails
- **WHEN** the renamed session cannot be opened after the file was renamed
- **THEN** the file is renamed back, the old session's tabs are still open, and the user is told the rename failed

#### Scenario: Invalid new name
- **WHEN** the user presses `Ctrl-r` on `test` and enters `a/b`
- **THEN** nothing changes and the switcher explains that `/` is not allowed

#### Scenario: Rename an open session with a running program
- **WHEN** the user renames the open session `test`, in which a program is running, to `scratch` and answers `y` to the warning
- **THEN** no further question is asked, `test`'s original tabs are closed and kitty is in `scratch`

#### Scenario: Rename to the name of another open session
- **WHEN** a session `startup` is open without a file in the sessions directory and the user renames `test` to `startup`
- **THEN** nothing changes and the switcher says a session with that name is open

#### Scenario: Change only the case of a name
- **WHEN** the user renames `test` to `Test`
- **THEN** the session is listed as `Test` and `test` is no longer listed

#### Scenario: Save during a rename
- **WHEN** sessions are saved after `test` was renamed to `scratch` and before `test`'s tabs are closed
- **THEN** `test.kitty-session` does not exist once the rename has finished

### Requirement: Delete a session
`Ctrl-d` on a session SHALL ask for confirmation with a `[y/N]` prompt that names the session. If the session has open tabs, the prompt SHALL say that they will be closed. If the session is the one the user is currently in, the prompt SHALL additionally say that the user will be moved to the previously active session, or to a session-less tab when there is none.

Answering `y` or `Y` SHALL delete the session: remove its file and close all of its open tabs, without a further confirmation even when programs are running in them. A tab of the session SHALL be closed also when it holds a window that belongs to no session. When the user is currently in the session, the switcher SHALL first move them to the most recently active session that is still open or, if there is none, to a tab that belongs to no session, and only then close the session's tabs. If there is no tab outside the session to move to, the delete SHALL be refused without asking for confirmation: the file and the tabs SHALL be left unchanged and the user SHALL be told why.

Any other answer SHALL keep the session unchanged. The picker SHALL be shown again afterwards unless the user was in the deleted session, in which case the picker SHALL exit. A deleted session's file SHALL NOT reappear when sessions are saved later or while the delete is in progress. If kitty cannot be asked whether the session is open, nothing SHALL be changed and the user SHALL be told why.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Confirm deletion
- **WHEN** the user presses `Ctrl-d` on `test`, which has no open tabs, and answers `y`
- **THEN** `test.kitty-session` is removed, no tab changes, and the picker no longer lists `test`

#### Scenario: Delete an open session the user is not in
- **WHEN** the user is in `config`, presses `Ctrl-d` on `docker`, which has open tabs, and answers `y`
- **THEN** the prompt warned that `docker`'s tabs will be closed, `docker.kitty-session` is removed, `docker`'s tabs are closed, the user stays in `config`, and the picker is shown again without `docker`

#### Scenario: Delete the current session with a previous session
- **WHEN** the user went from `config` to `docker`, presses `Ctrl-d` on `docker` and answers `y`
- **THEN** the prompt said the user would be moved to the previous session, the user lands in `config`, `docker`'s tabs are closed, and a later save does not recreate `docker.kitty-session`

#### Scenario: Delete the current session without a previous session
- **WHEN** kitty started with a session-less tab, the user opened `docker` once, presses `Ctrl-d` on `docker` and answers `y`
- **THEN** the user lands in the session-less tab and `docker`'s tabs are closed

#### Scenario: Nowhere to go
- **WHEN** the user is in `docker`, which holds every open tab, and presses `Ctrl-d` on `docker`
- **THEN** the file and the tabs are left unchanged and the user is told the session cannot be deleted because there is no other tab to move to

#### Scenario: Decline deletion
- **WHEN** the user presses `Ctrl-d` on `test` and answers `n` or just presses Enter
- **THEN** `test.kitty-session` is kept and its tabs stay open

#### Scenario: A program is running in the deleted session
- **WHEN** the user deletes `docker`, in which a program is running, and answers `y`
- **THEN** no further question is asked and `docker`'s tabs are closed

#### Scenario: The previous session was deleted too
- **WHEN** the user went from `a` to `b` to `c`, deletes `c`, and then deletes `b`
- **THEN** the user lands in `b` after the first delete and in `a` after the second

#### Scenario: Save during a delete
- **WHEN** sessions are saved after `docker`'s file was removed and before its tabs are closed
- **THEN** `docker.kitty-session` does not exist once the delete has finished

#### Scenario: kitty does not answer
- **WHEN** the user presses `Ctrl-d` on `docker` and kitty's remote control reports an error
- **THEN** the file is kept and the switcher shows the error

### Requirement: Leave the picker
Pressing Esc, or pressing Enter with no item selected, SHALL close the picker without changing anything.

#### Scenario: Escape
- **WHEN** the user presses Esc in the picker
- **THEN** the picker closes and the current session is unchanged

### Requirement: Session names
A session name SHALL be accepted when, after trimming surrounding whitespace, it is not empty, does not start with `.`, does not contain `/`, `\`, `'`, `"` or control characters, does not end with `.session`, `.kitty-session` or `.kitty_session` (kitty drops these endings from a session's name), and is not `[No Session]`. Spaces inside a name SHALL be allowed. When a name is refused, the switcher SHALL say why and create nothing. Every operation of the switcher (open, create, rename, delete) SHALL work for any accepted name, including names with spaces, names that start with `-` and names that contain `$`. Names that differ only in the kind of space SHALL be treated as different sessions.

_Verification: every scenario is run by `tests/e2e/run.py`; all passed in a hidden, isolated kitty 0.47.4 on 2026-12-25._

#### Scenario: Name with spaces
- **WHEN** the user creates a session named `my project`, opens it later from the picker, and deletes it
- **THEN** `my project.kitty-session` is created, opening switches to that session, and deleting removes the file and closes that session's tabs

#### Scenario: Name that would leave the sessions directory
- **WHEN** the user enters `../evil` or `a/b` as a new session name
- **THEN** the switcher explains that `/` is not allowed and nothing is created

#### Scenario: Name that collides with the pseudo entry or the file extension
- **WHEN** the user enters `[No Session]`, `notes.kitty-session` or `notes.session`
- **THEN** the switcher refuses the name and nothing is created

#### Scenario: Surrounding whitespace
- **WHEN** the user enters `  blog  `
- **THEN** the session is created as `blog.kitty-session`

#### Scenario: Name with a dollar sign
- **WHEN** the user creates a session named `a$HOME`
- **THEN** `a$HOME.kitty-session` is created and kitty switches to the session `a$HOME`

#### Scenario: Names that differ only in the kind of space
- **WHEN** `a b` (with an ASCII space) and `a　b` (with a full-width space) are both open and the user deletes `a b`
- **THEN** only the tabs of `a b` are closed and `a　b` stays open

### Requirement: Errors are visible
When an operation of the switcher fails, the switcher SHALL show the reason in a message that stays until the user presses Enter, and SHALL NOT close the picker silently or panic. Errors that prevent the picker from working at all (for example fzf cannot be started, or the sessions directory cannot be read) SHALL be shown the same way before the picker exits.

#### Scenario: fzf is missing
- **WHEN** the picker is started and fzf cannot be run
- **THEN** a message says fzf could not be started, waits for Enter, and the picker exits

#### Scenario: Sessions directory is unreadable
- **WHEN** the sessions directory exists but cannot be read
- **THEN** a message with the reason is shown, waits for Enter, and the picker exits

### Requirement: Missing sessions directory
If the sessions directory does not exist, the picker SHALL list only `[No Session]` and work normally, and SHALL create the directory when the first session file is created.

#### Scenario: First use
- **WHEN** `~/.config/kitty/sessions` does not exist and the user opens the picker
- **THEN** the picker lists only `[No Session]`, and creating a session named `blog` creates the directory and `blog.kitty-session`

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
