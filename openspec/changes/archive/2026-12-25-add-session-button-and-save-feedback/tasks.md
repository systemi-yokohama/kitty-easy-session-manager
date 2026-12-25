# Tasks

## 1. Tab bar and watcher
- [x] 1.1 Read shortcuts from kitty's options in `shortcuts.py`; verify with unit tests for symbols, remapping and missing mappings
- [x] 1.2 Draw the session button and open the switcher on a click; verify with the "Session button" scenarios
- [x] 1.3 Show the result of a save in the tab bar; verify with the "Save result in the tab bar" scenarios and a unit test that an error while showing it does not fail the save

## 2. Optional shortcut line
- [x] 2.1 Add `extras/shortcut-hints/window_title_bar.py`; verify with the "Shortcut line" scenarios

## 3. Docs
- [x] 3.1 README: button, save result, optional line, layout; verify by comparing with the specs
- [x] 3.2 Add the real mouse, the colors and the line to `tests/e2e/manual-checks.md`; verify that each step names the expected result

## 4. Verify
- [x] 4.1 Run the unit tests and every scenario in a live, isolated kitty 0.47.4; verify zero failures
