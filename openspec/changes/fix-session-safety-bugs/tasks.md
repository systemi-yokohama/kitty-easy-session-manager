# Tasks

Prerequisite: the two open changes are finished first. Their tasks are checked one by one in the live kitty, starting with the `[No Session]` fix in `no-session-creates-tab`, and both are archived before this change.

## 1. Switcher

- [ ] 1.1 Escape names by code point and write `$` as `$$` in action arguments; verify with unit tests for spaces, full-width spaces, quotes and `$`
- [ ] 1.2 Refuse names ending in `.session` and `.kitty_session`, and strip the extension only once; verify with unit tests
- [ ] 1.3 List only files with a name, sorted without regard to case; verify with a unit test
- [ ] 1.4 Return yes, no or an error from state queries, and stop delete and rename on an error; verify with a unit test for the message and the scenario "kitty does not answer"
- [ ] 1.5 Close sessions without kitty's second question and remove a file that a concurrent save brought back; verify with the running-program and save-during scenarios
- [ ] 1.6 Walk back through the session history after deleting the current session; verify with "The previous session was deleted too"
- [ ] 1.7 Refuse the name of an open session on create and rename, and allow a change of case only; verify with the matching scenarios

## 2. Watcher and tab bar

- [ ] 2.1 Save to absolute paths with exact name matching; verify with unit tests and the `-x` and full-width space scenarios
- [ ] 2.2 Ignore a notification that cannot be shown; verify with a unit test and the scenario "Notifications are unavailable"
- [ ] 2.3 Limit the session block to half of the tab bar; verify with a unit test and the scenario "Long session name"

## 3. Docs

- [ ] 3.1 README: name rules, sorting, delete and rename behavior, the sessions directory, repository layout, how to run the tests; verify by comparing each statement with the specs

## 4. Verify in a live kitty

- [ ] 4.1 Add the end-to-end suite under `tests/e2e`; verify that it fails when a scenario in the specs has no test
- [ ] 4.2 Confirm that no command reaches the user's own kitty; verify by comparing its window list before and after, read only, or by its process and the test's socket when it cannot be read
- [ ] 4.3 Run every scenario of the three specs; verify zero failures and a recorded reason for each one that cannot be checked
- [ ] 4.4 Write the steps for the checks left to the user (`cmd+s`, `cmd+shift+s`, several OS windows, the look of the tab bar); verify that each step names the expected result
- [ ] 4.5 `cargo test`, `cargo clippy`, `cargo build --release` and `openspec validate --all --strict` pass
