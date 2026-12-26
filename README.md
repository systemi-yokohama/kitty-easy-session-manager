# Kitty Easy Session Manager (Kitty ESM)

<div align="center">

##### Make it esay to handle sessions on Kitty Terminal

[![Rust](https://img.shields.io/badge/rust-%23E05D44.svg?style=for-the-badge&logo=rust&logoColor=white)](https://rust-lang.org/)
[![Python](https://img.shields.io/badge/python-%233776AB.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FZF](https://img.shields.io/badge/fzf-%23ED417D.svg?style=for-the-badge&logo=fzf&logoColor=white)](https://github.com/junegunn/fzf)

<img src="assets/esm-logo-medium.png" alt="esm-logo" width="320" />

</div>

A small session manager for [kitty](https://sw.kovidgoyal.net/kitty/) that makes named kitty sessions easier to create, switch, rename, delete, display, and save.

The project currently contains three pieces:

- `kitty-esm-switcher`: a Rust CLI that opens an `fzf` picker for kitty session files.
- `tab_bar.py`: a custom kitty tab bar renderer that shows the active session name before the normal tabs.
- `watcher.py`: a kitty watcher/kitten helper that saves loaded sessions and can save on quit.

## Current Assumptions

This is currently tailored to a personal kitty setup:

- Session files are stored in `~/.config/kitty/sessions`.
- Session files use the `.kitty-session` extension.
- `fzf` is expected to be available on `PATH`.
- Nerd Fonts are usable on your terminal to display the session icon on tab bar.
- Notifications use `osascript`, so the watcher notification path is macOS-specific.

These paths are not configurable yet.

## Requirements

- kitty
- Rust toolchain
- `fzf`
- macOS, if you want the current notification behavior in `watcher.py`

## Installation

> This project is still highly under development. The install flow is manual, paths are not configurable yet, and future versions may change the setup.

Clone this repository into your kitty config directory:

```sh
git clone https://github.com/systemi-yokohama/kitty-easy-session-manager ~/.config/kitty/easy-session-manager
cd ~/.config/kitty/easy-session-manager
```

Build the switcher binary from the cloned repository:

```sh
cargo build --release
```

The sessions directory `~/.config/kitty/sessions` is created when you create your first session.

Add the ESM watcher, tab bar, tab filtering, and key mappings to `~/.config/kitty/kitty.conf`:

```conf
# Autosave watcher
watcher $HOME/.config/kitty/easy-session-manager/watcher.py

# Show only tabs of the active tab's session. When the active tab has no session,
# only session-less tabs are shown. Don't use `session:~`: it also pulls in the
# tabs of the most recently loaded session.
tab_bar_filter session:.

tab_bar_style custom
tab_powerline_style round
tab_bar_min_tabs 1

# Save all open sessions. The result is shown in the tab bar and as a notification.
map cmd+s kitten $HOME/.config/kitty/easy-session-manager/watcher.py save-active-session-with-notification

# Open the session switcher in an overlay window.
map cmd+shift+s launch --type=overlay --allow-remote-control $HOME/.config/kitty/easy-session-manager/target/release/kitty-esm-switcher
```

Restart kitty after updating the config.

## Uninstallation

Remove the cloned repository:

```sh
rm -rf ~/.config/kitty/easy-session-manager
```

Remove the ESM lines from `~/.config/kitty/kitty.conf` if you added them:

```conf
watcher $HOME/.config/kitty/easy-session-manager/watcher.py
tab_bar_filter session:.
tab_bar_style custom
tab_powerline_style round
tab_bar_min_tabs 1
map cmd+s kitten $HOME/.config/kitty/easy-session-manager/watcher.py save-active-session-with-notification
map cmd+shift+s launch --type=overlay --allow-remote-control $HOME/.config/kitty/easy-session-manager/target/release/kitty-esm-switcher
```

Session files are stored in `~/.config/kitty/sessions`. Remove that directory only if you no longer need the saved sessions.

## Build

```sh
cargo build --release
```

The binary is created at:

```text
target/release/kitty-esm-switcher
```

## Usage

Run the switcher from a kitty window:

```sh
target/release/kitty-esm-switcher
```

The picker lists `[No Session]` first and then the saved sessions, sorted without regard to upper and lower case. It supports:

- `Enter`: open the selected session. Selecting `[No Session]` focuses a tab that does not belong to any session, such as the tabs kitty opened at startup. If there is none, it opens one in the current directory.
- `Ctrl-n`: create a new, empty session (prompts for a name) and switch to it
- `Ctrl-s`: save the tabs you are working in as a session (prompts for a name). It turns all session-less tabs of the current window into that session. Running programs and scrollback are kept. In a tab that already belongs to a session it only says so.
- `Ctrl-r`: rename the selected session. A session that is not open only has its file renamed. For an open session you are warned first: its tabs are closed and re-opened from a saved snapshot under the new name (running programs are started again, scrollback is lost). If re-opening fails, the rename is undone. Changing only upper and lower case works too.
- `Ctrl-d`: delete the selected session (asks for confirmation). Its file is removed and its open tabs are closed, together with the programs running in them. If you are in that session, you are first moved to the most recent session that is still open, or to `[No Session]` if there is none. It is refused when there is no other tab to move to.
- `Esc`: close the picker

When something fails, the picker shows the reason and waits for `Enter`.

`Ctrl-r` and `Ctrl-d` do nothing on `[No Session]`.

New sessions are written as minimal kitty session files containing one tab and one launched shell.

Session names may contain spaces. A name is refused (with the reason shown) if it is empty, starts with `.`, contains `/`, `\`, a quote or a control character, ends with `.session`, `.kitty-session` or `.kitty_session`, or is `[No Session]`. A name is also refused while another session with that name is open.

## Kitty Files

### Tab Bar

`tab_bar.py` is intended to be used as kitty's custom tab bar file. It draws a session block before the regular tabs. The block takes at most half of the tab bar; a longer session name is cut with `…`.

At the right end it shows a button, `Sessions ⌘⇧S`, that opens the switcher when clicked. The shortcut is read from your key mappings. The button is hidden while the tabs need the space. kitty has no official way to react to clicks in a custom tab bar, so a future kitty version may break the click; the shortcut keeps working. The button needs `tab_bar_align left` (the default) and a horizontal tab bar.

After a save, the same place shows the result for about three seconds, for example `✓ Saved 2 sessions`.

Relevant kitty config:

```conf
tab_bar_style custom
tab_powerline_style round
tab_bar_min_tabs 1
```

### Watcher

`watcher.py` uses kitty's Python APIs to save loaded sessions into the session directory. It can be wired into kitty as a watcher or invoked as a kitten-style helper, depending on your kitty config.

The watcher saves each loaded session with a `.kitty-session` filename and uses kitty's `save_as_session` behavior with foreground process tracking enabled.

Both the save key (`cmd+s`) and quitting kitty save **all** loaded named sessions, not only the active one. Tabs that belong to no session are not saved. If saving fails, quitting is stopped and a notification shows the reason. A notification that cannot be shown stops nothing. macOS hides notifications while a Focus such as Do Not Disturb is on; the result in the tab bar is shown anyway.

### Shortcut Line (optional)

`extras/shortcut-hints/window_title_bar.py` is not part of the session manager. It shows basic tab shortcuts in a line at the bottom of the window: rename, previous and next, new tab, save. It only displays them; clicking does nothing. It takes one row, and each split window has its own.

```sh
ln -s easy-session-manager/extras/shortcut-hints/window_title_bar.py ~/.config/kitty/window_title_bar.py
```

```conf
window_title_bar bottom
window_title_bar_min_windows 1
window_title_bar_align left
window_title_template "{custom}"
```

## Tests

```sh
cargo test
python3 -m unittest discover tests
cargo build --release && python3 tests/e2e/run.py
```

`tests/e2e/run.py` runs every scenario in `openspec/specs` in hidden, throwaway kitty instances with their own home directory and remote-control socket, so it does not touch your kitty or your sessions. It needs kitty in `/Applications` (or `KITTY_BIN_DIR`) and `fzf`. It cannot press the `cmd+s` and `cmd+shift+s` keys; it runs the actions they are mapped to.

## Repository Layout

```text
.
├── Cargo.toml
├── Cargo.lock
├── LICENSE
├── README.md
├── assets/
├── extras/
│   └── shortcut-hints/
├── openspec/
├── src/
│   ├── main.rs
│   ├── sessions.rs
│   └── ui.rs
├── tests/
├── shortcuts.py
├── tab_bar.py
└── watcher.py
```

## License

MIT
