# Spec Delta

## MODIFIED Requirements

### Requirement: Session listing
The picker SHALL list `[No Session]` first, followed by every `<name>.kitty-session` file in `~/.config/kitty/sessions`, shown as `<name>` without the extension and sorted alphabetically without regard to upper and lower case. Files with any other extension, directories, and a file with nothing before the extension SHALL NOT be listed.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

#### Scenario: Saved sessions are listed
- **WHEN** the sessions directory contains `docker.kitty-session`, `config.kitty-session` and `notes.txt`
- **THEN** the picker shows `[No Session]`, `config`, `docker` in that order and does not show `notes`

#### Scenario: Mixed case
- **WHEN** the sessions directory contains `Zed.kitty-session`, `apple.kitty-session` and `Blog.kitty-session`
- **THEN** the picker shows `[No Session]`, `apple`, `Blog`, `Zed` in that order

#### Scenario: Entries that are not sessions
- **WHEN** the sessions directory contains a directory `old.kitty-session` and a file named `.kitty-session`
- **THEN** neither is listed

### Requirement: Create a session
`Ctrl-n` SHALL prompt for a session name and, if the name is valid, non-empty and no session file with that name exists, create `<name>.kitty-session` containing one tab with one shell and switch kitty to it. After a successful switch the picker SHALL exit. An empty name SHALL create nothing silently; an invalid name, an existing name, or the name of a session that is open without a file in the sessions directory SHALL create nothing and overwrite nothing and SHALL say why. In all those cases the picker SHALL be shown again. If the session file is created but the switch does not happen, the switcher SHALL say so and keep the picker open.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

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

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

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

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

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

### Requirement: Session names
A session name SHALL be accepted when, after trimming surrounding whitespace, it is not empty, does not start with `.`, does not contain `/`, `\`, `'`, `"` or control characters, does not end with `.session`, `.kitty-session` or `.kitty_session` (kitty drops these endings from a session's name), and is not `[No Session]`. Spaces inside a name SHALL be allowed. When a name is refused, the switcher SHALL say why and create nothing. Every operation of the switcher (open, create, rename, delete) SHALL work for any accepted name, including names with spaces, names that start with `-` and names that contain `$`. Names that differ only in the kind of space SHALL be treated as different sessions.

_Verification: the previous behavior was audited in an isolated kitty 0.47.4 on 2026-12-25 (see the proposal of `fix-session-safety-bugs`); the behavior described here is verified when that change is applied._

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
