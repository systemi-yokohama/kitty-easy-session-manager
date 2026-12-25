# Save session-less tabs as a session

## Why
Work often starts in the tabs kitty opens at startup, outside any session. There is no way to keep that work: a new session starts empty, and saving skips tabs without a session.

## What Changes
- `Ctrl-s` in the switcher asks for a name and turns the session-less tabs into a session with that name, without restarting anything.

## Capabilities

### Modified Capabilities
- `session-switcher`: new requirement "Save tabs as a session"

## Impact
`src/main.rs`, `src/sessions.rs`, `src/ui.rs`, `watcher.py`, tests, README. No configuration change.
