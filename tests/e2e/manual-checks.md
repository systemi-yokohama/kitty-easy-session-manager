# Checks to do by hand

`run.py` works in a hidden kitty and cannot press macOS shortcuts or look at colors. After installing a new version and restarting kitty, check:

1. Press `cmd+shift+s`. The picker opens over the current window. Press `Esc`; it closes.
2. Create a session named `check` with `Ctrl-n`. The tab bar shows only `check` and `new tab`, in the usual colors and shape.
3. Press `cmd+s`. The right end of the tab bar shows `✓ Saved N sessions` for about three seconds. Unless a Focus such as Do Not Disturb is on, a macOS notification from `Kitty` reads `Saved N kitty sessions`, where N is the number of open sessions.
4. Run `sleep 100` in `check`, open the picker and delete `check` with `Ctrl-d` and `y`. No second question appears, and you are back in the previous session.
5. With two OS windows open, each showing a different session, delete the session you are in. You land in the other session, and its OS window comes to the front.
6. Click `Sessions ⌘⇧S` at the right end of the tab bar with the mouse. The picker opens. Dragging and double-clicking tabs still works.
7. In a window without a session, run something, open the picker, press `Ctrl-s` and enter a name. The tab bar changes from `no session` to that name at once and the program keeps running.
8. With the optional shortcut line enabled, the bottom of the window shows `Rename tab ⌘⇧I` and the other shortcuts on the window's background color.
