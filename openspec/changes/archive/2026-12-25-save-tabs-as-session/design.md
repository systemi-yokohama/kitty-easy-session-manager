# Design

## Context
kitty tells sessions apart by the name kept on each tab and window (`created_in_session_name`). It offers no command to change it.

## Decisions
- **A key of its own instead of a question after `Ctrl-n`.** `Ctrl-n` means "start empty". A question would add a step to every new session, and a wrong answer would move the running work.
- **Set the name on the running tabs.** Opening a saved copy, as rename does, would restart programs and lose scrollback. The names are set first, because saving selects tabs by session, and put back if saving fails. This is not a public API; the end-to-end tests cover it.
- **The tabs shown in the tab bar.** These are the session-less tabs of the current OS window. Tabs of other OS windows are out of sight and stay.
- **Done by `watcher.py`.** The work must happen inside kitty. The switcher finds the file next to its own binary's repository and runs it with `kitten @ action kitten`. An error raised there is returned to the switcher, which shows it.

## Risks
- A window that belongs to a session but sits in a session-less tab keeps its session.
- Verified with kitty 0.47.4; in 0.48.2 the same attributes were only read in the code.
