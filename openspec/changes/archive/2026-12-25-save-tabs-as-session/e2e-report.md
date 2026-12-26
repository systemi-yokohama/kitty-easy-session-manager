| Capability | Scenario | Result | Observed |
|---|---|---|---|
| session-switcher | Saved sessions are listed | pass | ['[No Session]', 'config', 'docker'] |
| session-switcher | Mixed case | pass | ['[No Session]', 'apple', 'Blog', 'Zed'] |
| session-switcher | Entries that are not sessions | pass | 2/2 entries, neither listed |
| session-switcher | Open a saved session | pass | in docker, picker closed |
| session-switcher | The switch does not happen | pass | message shown, picker stays |
| session-switcher | Go back to the startup tab | pass | startup tab focused, picker closed |
| session-switcher | The session-less tab was closed | pass | one new tab without a session, in the same directory |
| session-switcher | A session-less tab already exists | pass | same tab twice, no tab added |
| session-switcher | Creation fails | pass | reason shown, picker stays |
| session-switcher | Keep the current work | pass | same tabs and processes, saved, ordinary afterwards |
| session-switcher | The new session is an ordinary session | pass | same tabs and processes, saved, ordinary afterwards |
| session-switcher | Other tabs stay as they are | pass | only the tab in the picker's OS window changed |
| session-switcher | Already in a session | pass | says so, nothing changed |
| session-switcher | The name cannot be used | pass | nothing changed |
| session-switcher | The tabs cannot be saved | pass | reason shown, tabs without a session |
| session-switcher | Rename is ignored on the pseudo entry | pass | no prompt for ctrl-r and ctrl-d |
| session-switcher | Create a new session | pass | one shell tab, in blog, no overlay left behind |
| session-switcher | Name already taken | pass | file unchanged, reason shown |
| session-switcher | Empty name | pass | nothing created, list shown |
| session-switcher | Created but not opened | pass | message shown, blog listed |
| session-switcher | Name of an open session without a file | pass | refused, nothing created |
| session-switcher | Rename to a free name | pass | file renamed, no tab changed |
| session-switcher | Rename to an existing name | pass | both files unchanged, reason shown |
| session-switcher | Rename an open session | pass | two tabs moved to scratch, old tabs closed |
| session-switcher | Similar names are not mixed up | pass | test2 untouched |
| session-switcher | Warning is declined | pass | nothing changed for n and Enter |
| session-switcher | Reopening fails | pass | rename undone, tabs open, reason shown |
| session-switcher | Invalid new name | pass | refused with the reason |
| session-switcher | Rename an open session with a running program | pass | no second question, program is in the snapshot |
| session-switcher | Rename to the name of another open session | pass | refused, nothing changed |
| session-switcher | Change only the case of a name | pass | works for a closed and an open session |
| session-switcher | Save during a rename | pass | the old file did not come back |
| session-switcher | Confirm deletion | pass | file removed, no tab changed |
| session-switcher | Delete an open session the user is not in | pass | docker closed, still in config, picker stays |
| session-switcher | Delete the current session with a previous session | pass | in config, a later save does not bring docker back |
| session-switcher | Delete the current session without a previous session | pass | in the session-less tab |
| session-switcher | Nowhere to go | pass | refused with the reason |
| session-switcher | Decline deletion | pass | kept for n and Enter |
| session-switcher | A program is running in the deleted session | pass | no second question, tabs closed |
| session-switcher | The previous session was deleted too | pass | c -> b -> a |
| session-switcher | Save during a delete | pass | the file did not come back |
| session-switcher | kitty does not answer | pass | delete and rename refused, error shown |
| session-switcher | Escape | pass | closed by Esc and by Enter without a match |
| session-switcher | Name with spaces | pass | created, reopened and deleted |
| session-switcher | Name that would leave the sessions directory | pass | both refused |
| session-switcher | Name that collides with the pseudo entry or the file extension | pass | 8 names refused with a reason |
| session-switcher | Surrounding whitespace | pass | blog.kitty-session |
| session-switcher | Name with a dollar sign | pass | created, and renamed to b$$c |
| session-switcher | Names that differ only in the kind of space | pass | only `a b` closed |
| session-switcher | fzf is missing | pass | Could not start fzf (No such file or directory (os error 2)). Is it installed and on PATH? Press Enter to close. |
| session-switcher | Sessions directory is unreadable | pass | reason shown, closes on Enter |
| session-switcher | First use | pass | directory and session created |
| session-persistence | Two sessions loaded | pass | -e display notification "Saved 2 kitty sessions" with title "Kitty" |
| session-persistence | Save on macOS | pass | -e display notification "Saved 2 kitty sessions" with title "Kitty" |
| session-persistence | Only session-less tabs | pass | -e display notification "Saved 0 kitty sessions" with title "Kitty" |
| session-persistence | Quit with loaded sessions | pass | nothing saved before the answer, saved and quit after it |
| session-persistence | Quit not yet confirmed | pass | nothing saved before the answer, saved and quit after it |
| session-persistence | Startup tabs on quit | pass | no file created |
| session-persistence | Name with a space | pass | two tabs and one tab |
| session-persistence | Similar names | pass | one tab and two tabs |
| session-persistence | Name that looks like an option | pass | ('-x', '-1', '--match=all') saved, kitty quit |
| session-persistence | Names that differ only in the kind of space | pass | one tab each |
| session-persistence | Notifications are unavailable | pass | saved, kitty quit |
| session-tab-bar | Switching sessions | pass |  docker \| new tab |
| session-tab-bar | Session-less tabs are hidden inside a session | pass |  docker \| new tab |
| session-tab-bar | Inside a session | pass |  docker \| new tab |
| session-tab-bar | Back to session-less tabs | pass |  no session \| new tab |
| session-tab-bar | Session-less tab | pass |  no session \| new tab |
| session-tab-bar | Long session name | pass |  very-long-session-name-very-long-… \| new tab \| new tab |
| session-tab-bar | Explicit title wins | pass |  a \| sleep \| logs \| xxxxxxxxxxxxxxxxxxx… \| new tab |
| session-tab-bar | Foreground program | pass |  a \| sleep \| logs \| xxxxxxxxxxxxxxxxxxx… \| new tab |
| session-tab-bar | Idle shell | pass |  a \| sleep \| logs \| xxxxxxxxxxxxxxxxxxx… \| new tab |
| session-tab-bar | Long title | pass |  a \| sleep \| logs \| xxxxxxxxxxxxxxxxxxx… \| new tab |
| session-tab-bar | The button names the shortcut | pass |  a  new tab new tab   Sessions ⌘⇧S |
| session-tab-bar | Clicking the button | pass |  a  new tab new tab   Sessions ⌘⇧S |
| session-tab-bar | Clicking a tab | pass |  a  new tab new tab   Sessions ⌘⇧S |
| session-tab-bar | No shortcut is mapped | pass | Sessions |
| session-tab-bar | No room for the button | pass |  no session  … new tab new tab new tab  |
| session-persistence | Result of a save | pass | ✓ Saved 2 sessions, then Sessions ⌘⇧S |
| session-persistence | Nothing to save | pass | No sessions to save |
| session-persistence | The save fails | pass | ✗ Save failed: [Errno 13] Permission denied: '/private/tmp… |
| session-persistence | The tab bar is full | pass |  a  … n… n… n… n… n… n… n… n ✓ Saved 1 session |
| shortcut-hints | Default shortcuts | pass | Rename tab ⌘⇧I Prev / next tab ⌘⇧[ ] New tab ⌘T Save sessions ⌘S / title 1 |
| shortcut-hints | Split windows | pass | Rename tab ⌘⇧I Prev / next tab ⌘⇧[ ] New tab ⌘T Save sessions ⌘S / title 1 |
| shortcut-hints | A remapped and an unmapped action | pass | Rename tab ⌘E Prev / next tab ⌘⇧[ ] New tab ⌘T |
| shortcut-hints | Narrow window | pass | Rename tab ⌘⇧I Prev / next tab ⌘⇧[ ] |
| extra | The tests do not use the user's home directory | pass | HOME and the shell history are in the throwaway directory |
| extra | A failed save blocks quitting and is reported | pass | still running, reason in the notification |
| extra | A saved session is restored after a restart | pass | three tabs, directory, program and title |
| extra | The session button works after reloading the config | pass | one click opens one picker |
| extra | The open picker is not saved | pass | only the shell is in the file |
| extra | A tab with a window outside the session is closed too | pass | tab closed |
| extra | Unusual names work from create to delete | pass | 10 names |
| extra | Ctrl-C at a prompt cancels | pass | nothing changed |
| extra | HOME is not set | pass | reason shown |
| extra | The file cannot be created, renamed or removed | pass | three reasons shown, file kept |
