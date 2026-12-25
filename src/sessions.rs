use std::fs;
use std::os::unix::fs::MetadataExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use crate::ui::{prompt, show_message};

/// Pseudo entry for tabs that were not created from any session file
/// (e.g. the tabs kitty opens at startup, before anything is saved).
pub const NO_SESSION: &str = "[No Session]";
const SESSION_EXTENSION: &str = ".kitty-session";
/// kitty drops these endings from a session's name, so a name cannot end with one.
const RESERVED_ENDINGS: [&str; 3] = [".session", SESSION_EXTENSION, ".kitty_session"];

fn command_path(command: &str, fallbacks: &[&str]) -> PathBuf {
    if let Some(path) = std::env::var_os("PATH") {
        for dir in std::env::split_paths(&path) {
            let candidate = dir.join(command);
            if candidate.is_file() {
                return candidate;
            }
        }
    }

    fallbacks
        .iter()
        .map(PathBuf::from)
        .find(|path| path.is_file())
        .unwrap_or_else(|| PathBuf::from(command))
}

fn kitten_command() -> Command {
    Command::new(command_path(
        "kitten",
        &[
            "/Applications/kitty.app/Contents/MacOS/kitten",
            "/opt/homebrew/bin/kitten",
            "/usr/local/bin/kitten",
        ],
    ))
}

/// Quote an argument for `kitten @ action`, which re-splits its arguments shell-style and then
/// expands `$VAR` even inside quotes (`$$` is a literal `$`).
fn quote_action_arg(arg: &str) -> String {
    format!("'{}'", arg.replace('\'', "'\\''").replace('$', "$$"))
}

/// Check a typed session name and return it trimmed, or say why it is refused.
pub fn validate_session_name(input: &str) -> Result<String, String> {
    let name = input.trim();
    if name.is_empty() {
        return Err("The name is empty.".to_string());
    }
    if name.starts_with('.') {
        return Err("The name must not start with '.'.".to_string());
    }
    if let Some(c) = name
        .chars()
        .find(|c| matches!(c, '/' | '\\' | '\'' | '"') || c.is_control())
    {
        let shown = match c {
            '/' => "a slash",
            '\\' => "a backslash",
            '\'' => "a single quote",
            '"' => "a double quote",
            _ => "control characters",
        };
        return Err(format!("The name must not contain {}.", shown));
    }
    if let Some(ending) = RESERVED_ENDINGS.iter().find(|e| name.ends_with(*e)) {
        return Err(format!("The name must not end with '{}'.", ending));
    }
    if name == NO_SESSION {
        return Err(format!("'{}' is reserved.", name));
    }
    Ok(name.to_string())
}

pub fn session_dir() -> Result<PathBuf, String> {
    let home = std::env::var("HOME").map_err(|_| "HOME is not set.".to_string())?;
    Ok(PathBuf::from(home).join(".config/kitty/sessions"))
}

/// A missing directory is an empty list; it is created when the first session is created.
pub fn list_sessions(dir: &Path) -> Result<Vec<String>, String> {
    let entries = match fs::read_dir(dir) {
        Ok(entries) => entries,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Ok(Vec::new()),
        Err(err) => {
            return Err(format!(
                "Could not read the sessions directory '{}': {}.",
                dir.display(),
                err
            ))
        }
    };
    let mut sessions: Vec<String> = entries
        .filter_map(|e| e.ok())
        .filter(|e| e.path().is_file())
        .filter_map(|e| {
            let name = e.file_name().to_string_lossy().into_owned();
            name.strip_suffix(SESSION_EXTENSION).map(str::to_string)
        })
        .filter(|name| !name.is_empty())
        .collect();
    sessions.sort_by_cached_key(|name| (name.to_lowercase(), name.clone()));
    Ok(sessions)
}

pub fn session_filename(session: &str) -> String {
    format!("{}{}", session, SESSION_EXTENSION)
}

/// The session name of a file name. Strips the extension once, as a name may repeat it.
fn session_name(filename: &str) -> &str {
    filename.strip_suffix(SESSION_EXTENSION).unwrap_or(filename)
}

/// True if both paths are the same file, e.g. `a` and `A` on a file system that ignores case.
fn same_file(a: &Path, b: &Path) -> bool {
    match (fs::metadata(a), fs::metadata(b)) {
        (Ok(a), Ok(b)) => a.dev() == b.dev() && a.ino() == b.ino(),
        _ => false,
    }
}

/// Poll until `condition` holds; kitty applies remote actions asynchronously.
fn wait_until(condition: impl Fn() -> bool) -> bool {
    for _ in 0..10 {
        if condition() {
            return true;
        }
        std::thread::sleep(std::time::Duration::from_millis(100));
    }
    condition()
}

/// Switch to a session. `kitten @ action goto_session` exits 0 even when it did nothing, so
/// success is decided from kitty's state: the user must end up focused in that session.
pub fn goto_session(dir: &Path, session: &str) -> Result<(), String> {
    let name = session_name(session);
    let path = dir.join(session);
    let output = kitten_command()
        .args([
            "@",
            "action",
            "goto_session",
            &quote_action_arg(&path.to_string_lossy()),
        ])
        .output()
        .map_err(|err| format!("Could not run kitten: {}.", err))?;
    if !output.status.success() {
        return Err(format!(
            "Could not open '{}': {}",
            name,
            String::from_utf8_lossy(&output.stderr).trim()
        ));
    }
    if wait_until(|| in_session(name) == Ok(true)) {
        Ok(())
    } else {
        Err(format!("Could not open '{}': kitty did not switch to it.", name))
    }
}

/// Go to a tab that belongs to no session, creating one when none exists.
pub fn goto_no_session() -> Result<(), String> {
    if !any_tab_matches(SESSIONLESS_TAB)? {
        // `overlay_parent` is the window below the picker, whose directory the new tab gets;
        // `!` keeps the tab out of that window's session.
        let output = kitten_command()
            .args([
                "@",
                "launch",
                "--type=tab",
                "--cwd=current",
                "--source-window=state:overlay_parent",
                "--add-to-session=!",
            ])
            .output()
            .map_err(|err| format!("Could not run kitten: {}.", err))?;
        if !output.status.success() {
            return Err(format!(
                "Could not create a tab: {}",
                String::from_utf8_lossy(&output.stderr).trim()
            ));
        }
    }
    if focus_tab(SESSIONLESS_TAB) {
        Ok(())
    } else {
        Err("Could not go to a tab outside the sessions.".to_string())
    }
}

/// Why `name` cannot be used for a session file yet, if so. kitty tells sessions apart by name
/// only, so a session that is open from elsewhere would be mixed up with the new one.
fn name_conflict(name: &str) -> Option<String> {
    match session_is_open(name) {
        Ok(false) => None,
        Ok(true) => Some(format!("A session named '{}' is already open.", name)),
        Err(err) => Some(err),
    }
}

/// Ask for the name of a new session. If it cannot be used, say why and return None.
fn ask_new_name(dir: &Path, question: &str) -> Option<String> {
    let input = prompt(question);
    if input.trim().is_empty() {
        return None;
    }
    let refused = match validate_session_name(&input) {
        Ok(name) if dir.join(session_filename(&name)).exists() => {
            format!("Session '{}' already exists.", name)
        }
        Ok(name) => match name_conflict(&name) {
            None => return Some(name),
            Some(reason) => reason,
        },
        Err(reason) => reason,
    };
    show_message(&refused);
    None
}

/// Run a command of watcher.py inside kitty, for the window the picker is in.
fn run_in_kitty(command: &str, args: &[&str]) -> Result<(), String> {
    // This program is <repository>/target/release/kitty-esm-switcher.
    let script = std::env::current_exe()
        .and_then(fs::canonicalize)
        .ok()
        .and_then(|exe| Some(exe.ancestors().nth(3)?.join("watcher.py")))
        .filter(|path| path.is_file())
        .ok_or("Could not find watcher.py next to the switcher.")?;
    let window = std::env::var("KITTY_WINDOW_ID").map_err(|_| "Not running in kitty.")?;
    let output = kitten_command()
        .args(["@", "action", "kitten"])
        .arg(quote_action_arg(&script.to_string_lossy()))
        .args([command, &window])
        .args(args.iter().map(|arg| quote_action_arg(arg)))
        .output()
        .map_err(|err| format!("Could not run kitten: {}.", err))?;
    if output.status.success() {
        return Ok(());
    }
    let stderr = String::from_utf8_lossy(&output.stderr);
    let reason = stderr.trim();
    Err(reason.strip_prefix("Error: ").unwrap_or(reason).to_string())
}

/// Turn the session-less tabs around the picker into a session, keeping everything running.
/// Returns true when the picker should exit.
pub fn save_tabs_as_session(dir: &Path) -> bool {
    if let Err(reason) = run_in_kitty("check-session-less", &[]) {
        show_message(&reason);
        return false;
    }
    let Some(name) = ask_new_name(dir, "Save these tabs as session: ") else {
        return false;
    };
    let result = run_in_kitty("save-tabs-as-session", &[&name]).and_then(|_| {
        if wait_until(|| in_session(&name) == Ok(true)) {
            Ok(())
        } else {
            Err("kitty did not change the tabs.".to_string())
        }
    });
    if let Err(reason) = &result {
        show_message(&format!("Could not save '{}': {}", name, reason));
    }
    result.is_ok()
}

/// Returns true when the picker should exit: the session was created and switched to.
pub fn create_session(dir: &Path) -> bool {
    let Some(name) = ask_new_name(dir, "New session name: ") else {
        return false;
    };
    let filename = session_filename(&name);
    let path = dir.join(&filename);
    // Minimal session: one tab + launch (opens default shell).
    // "launch" with no args uses kitty's configured shell.
    // The kitty-unserialize-data form in saved sessions is for
    // restoring existing windows and must not be used here.
    if let Err(err) = fs::create_dir_all(dir).and_then(|_| fs::write(&path, "new_tab\nlaunch\n")) {
        show_message(&format!("Failed to create '{}': {}.", filename, err));
        return false;
    }
    match goto_session(dir, &filename) {
        Ok(()) => true,
        Err(err) => {
            show_message(&format!(
                "Session '{}' was created but could not be opened. {}",
                name, err
            ));
            false
        }
    }
}

/// Save the current state of the session `name` to its own file `session`.
/// `kitten @ action` may report success even when nothing matched, so success means the file
/// was actually rewritten.
fn save_snapshot(dir: &Path, name: &str, session: &str) -> bool {
    let path = dir.join(session);
    let before = fs::metadata(&path).and_then(|m| m.modified()).ok();
    let status = kitten_command()
        .args([
            "@",
            "action",
            "save_as_session",
            "--save-only",
            "--use-foreground-process",
            &quote_action_arg(&format!("--match={}", session_match(name))),
            // Absolute, so that a name starting with '-' is not taken for an option.
            &quote_action_arg(&path.to_string_lossy()),
        ])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status();
    if !status.map(|s| s.success()).unwrap_or(false) {
        return false;
    }
    match (fs::metadata(&path).and_then(|m| m.modified()).ok(), before) {
        (Some(after), Some(before)) => after > before,
        (Some(_), None) => true,
        (None, _) => false,
    }
}

/// Returns true when the picker must exit: renaming an open session switches to the renamed
/// session, leaving the picker's overlay behind in a tab the user is no longer in.
pub fn rename_session(dir: &Path, session: &str) -> bool {
    let old = session_name(session);
    let input = prompt(&format!("Rename '{}' to: ", old));
    if input.trim().is_empty() {
        return false;
    }
    let new = match validate_session_name(&input) {
        Ok(name) => name,
        Err(reason) => {
            show_message(&reason);
            return false;
        }
    };
    if new == old {
        return false;
    }
    let new_filename = session_filename(&new);
    let new_path = dir.join(&new_filename);
    let old_path = dir.join(session);
    if new_path.exists() && !same_file(&old_path, &new_path) {
        show_message(&format!("'{}' already exists.", new));
        return false;
    }
    if let Some(reason) = name_conflict(&new) {
        show_message(&reason);
        return false;
    }
    let open = match session_is_open(old) {
        Ok(open) => open,
        Err(err) => {
            show_message(&err);
            return false;
        }
    };

    // Nothing is running in a session that is not open, so only the file changes.
    if !open {
        if let Err(err) = fs::rename(&old_path, &new_path) {
            show_message(&format!("Failed to rename '{}': {}.", old, err));
        }
        return false;
    }

    let confirm = prompt(&format!(
        "Renaming '{}' to '{}' closes its open tabs and re-opens them from a saved snapshot. \
         Running programs are started again and scrollback is lost. Continue? [y/N]: ",
        old, new
    ));
    if !confirm.eq_ignore_ascii_case("y") {
        return false;
    }

    // The old tabs are closed last, only once the renamed session is open, so a failure at any
    // earlier step leaves the old session as it was.
    if !save_snapshot(dir, old, session) {
        show_message(&format!(
            "Could not save a snapshot of '{}'. Nothing was changed.",
            old
        ));
        return false;
    }
    if let Err(err) = fs::rename(&old_path, &new_path) {
        show_message(&format!("Failed to rename '{}': {}.", old, err));
        return false;
    }
    if goto_session(dir, &new_filename).is_err() {
        let undone = fs::rename(&new_path, &old_path).is_ok();
        show_message(&format!(
            "Could not open '{}'. {}",
            new,
            if undone {
                format!("The rename was undone and '{}' is unchanged.", old)
            } else {
                format!("Its file is now '{}'; '{}' is still open.", new_filename, old)
            }
        ));
        return false;
    }
    close_session(dir, old);
    true
}

/// Escape a session name so it can be used inside a kitty `session:` match expression. Every
/// special character is written as its code point: kitty splits expressions at spaces, quotes and
/// parentheses, and `\s` would match any kind of space.
fn regex_escape(name: &str) -> String {
    let mut out = String::with_capacity(name.len());
    for c in name.chars() {
        match c as u32 {
            _ if c.is_alphanumeric() || c == '_' => out.push(c),
            code @ 0..=0xff => out.push_str(&format!("\\x{:02x}", code)),
            code @ 0x100..=0xffff => out.push_str(&format!("\\u{:04x}", code)),
            code => out.push_str(&format!("\\U{:08x}", code)),
        }
    }
    out
}

/// Tabs that belong to no session. When no tab matches, kitty matches windows instead, and the
/// picker's own overlay belongs to no session. `window_id` is only known for tabs (and is never
/// 0), so it changes nothing for tabs and makes the window search fail.
const SESSIONLESS_TAB: &str = "session:^$ and not window_id:0";

/// Whether `kitten @ ls` failed only because nothing matched.
fn is_no_match(stderr: &str) -> bool {
    stderr.contains("No matching") || stderr.contains("window_id is not a recognized location")
}

/// Ask kitty whether anything matches. An error is not a "no": treating an open session as
/// closed would remove its file and leave its tabs behind.
fn matches(option: &str, expr: &str) -> Result<bool, String> {
    let output = kitten_command()
        .args(["@", "ls", option, expr])
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .output()
        .map_err(|err| format!("Could not run kitten: {}.", err))?;
    if output.status.success() {
        return Ok(true);
    }
    let stderr = String::from_utf8_lossy(&output.stderr);
    if is_no_match(&stderr) {
        Ok(false)
    } else {
        Err(format!("kitty did not answer: {}", stderr.trim()))
    }
}

fn any_tab_matches(expr: &str) -> Result<bool, String> {
    matches("--match-tab", expr)
}

fn session_match(name: &str) -> String {
    format!("session:^{}$", regex_escape(name))
}

fn session_is_open(name: &str) -> Result<bool, String> {
    any_tab_matches(&session_match(name))
}

fn in_session(name: &str) -> Result<bool, String> {
    any_tab_matches(&format!("state:focused and {}", session_match(name)))
}

/// A tab outside the session that we can move to.
fn elsewhere_match(name: &str) -> String {
    format!(
        "not state:focused and not {} and not window_id:0",
        session_match(name)
    )
}

fn focus_tab(expr: &str) -> bool {
    kitten_command()
        .args(["@", "focus-tab", "--match", expr])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .map(|s| s.success())
        .unwrap_or(false)
}

/// Leave `name`: most recent session that is still open, then a session-less tab, then any other
/// tab. kitty keeps closed sessions in its history and `goto_session -N` silently does nothing
/// for them (or without history), so keep going back for a few steps.
fn move_away_from(name: &str) {
    let left = || in_session(name) == Ok(false);
    for step in 1..=10 {
        kitten_command()
            .args(["@", "action", "goto_session", &format!("-{}", step)])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .ok();
        if left() {
            return;
        }
    }
    focus_tab(SESSIONLESS_TAB);
    if left() {
        return;
    }
    focus_tab(&elsewhere_match(name));
}

/// Close everything that belongs to the session, whose file is already gone or renamed.
/// The `close_session` action is not used because it asks again when a program is running.
/// This may close the picker's own tab at the end, so nothing may follow it.
fn close_session(dir: &Path, name: &str) {
    let close = |what: &str| {
        kitten_command()
            .args(["@", what, "--ignore-no-match", "--match", &session_match(name)])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .ok();
    };
    close("close-window");
    wait_until(|| matches("--match", &session_match(name)) == Ok(false));
    // A save (cmd+s) while the session was still open wrote its file again. After changing only
    // the case of a name, the old path is the renamed file and must stay.
    if file_name_exists(dir, &session_filename(name)) {
        fs::remove_file(dir.join(session_filename(name))).ok();
    }
    // Tabs that still hold a window outside any session.
    close("close-tab");
}

/// Like `exists`, but exact also on a file system that ignores case.
fn file_name_exists(dir: &Path, filename: &str) -> bool {
    fs::read_dir(dir)
        .map(|entries| entries.flatten().any(|e| e.file_name() == filename))
        .unwrap_or(false)
}

/// Returns true when the picker must exit: the user was in the deleted session, so the picker's
/// overlay sits in a tab that no longer belongs anywhere useful and closes with the process.
pub fn delete_session(dir: &Path, session: &str) -> bool {
    let name = session_name(session);
    let state = session_is_open(name).and_then(|open| {
        let current = open && in_session(name)?;
        // Closing the last tabs would quit kitty, so refuse before touching anything.
        let stuck = current && !any_tab_matches(&elsewhere_match(name))?;
        Ok((open, current, stuck))
    });
    let (open, current, stuck) = match state {
        Ok(state) => state,
        Err(err) => {
            show_message(&err);
            return false;
        }
    };
    if stuck {
        show_message(&format!(
            "Cannot delete '{}': you are in it and there is no other tab to move to.",
            name
        ));
        return false;
    }

    let mut message = format!("Delete '{}'?", name);
    if open {
        message.push_str(" Its open tabs will be closed.");
    }
    if current {
        message.push_str(
            " You will be moved to the previous session, or to [No Session] if there is none.",
        );
    }
    let confirm = prompt(&format!("{} [y/N]: ", message));
    if !confirm.eq_ignore_ascii_case("y") {
        return false;
    }

    if let Err(err) = fs::remove_file(dir.join(session)) {
        show_message(&format!("Failed to delete '{}': {}.", name, err));
        return false;
    }

    if current {
        move_away_from(name);
    }
    if open {
        close_session(dir, name);
    }
    current
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_plain_and_spaced_names() {
        assert_eq!(validate_session_name("blog").unwrap(), "blog");
        assert_eq!(validate_session_name("  my project  ").unwrap(), "my project");
        assert_eq!(validate_session_name("a.b+c[1](2)").unwrap(), "a.b+c[1](2)");
    }

    #[test]
    fn refuses_unsafe_names() {
        for bad in [
            "", "   ", ".hidden", "..", "../evil", "a/b", "a\\b", "it's", "say \"hi\"",
            "tab\there", "notes.kitty-session", "notes.session", "notes.kitty_session", NO_SESSION,
        ] {
            assert!(validate_session_name(bad).is_err(), "{:?} should be refused", bad);
        }
    }

    #[test]
    fn regex_escape_keeps_names_one_token() {
        assert_eq!(regex_escape("my proj"), "my\\x20proj");
        assert_eq!(regex_escape("my\u{3000}proj"), "my\\u3000proj");
        assert_eq!(regex_escape("a.b\"c"), "a\\x2eb\\x22c");
        assert_eq!(regex_escape("x(2)"), "x\\x282\\x29");
        assert_eq!(regex_escape("日本_1"), "日本_1");
        assert_eq!(regex_escape("😀"), "\\U0001f600");
        assert_eq!(session_match("test"), "session:^test$");
        assert!(!session_match("my proj").contains(' '));
    }

    #[test]
    fn missing_sessions_directory_is_an_empty_list() {
        let dir = std::env::temp_dir().join("esm-test-definitely-missing-dir");
        let _ = fs::remove_dir_all(&dir);
        assert_eq!(list_sessions(&dir).unwrap(), Vec::<String>::new());
    }

    #[test]
    fn lists_only_session_files_sorted() {
        let dir = std::env::temp_dir().join(format!("esm-test-list-{}", std::process::id()));
        let _ = fs::remove_dir_all(&dir);
        fs::create_dir_all(&dir).unwrap();
        for f in ["b.kitty-session", "a b.kitty-session", "Ab.kitty-session", "notes.txt", ".kitty-session"] {
            fs::write(dir.join(f), "").unwrap();
        }
        fs::create_dir(dir.join("dir.kitty-session")).unwrap();
        assert_eq!(list_sessions(&dir).unwrap(), vec!["a b", "Ab", "b"]);
        fs::remove_dir_all(&dir).unwrap();
    }

    #[test]
    fn action_args_are_single_quoted() {
        assert_eq!(quote_action_arg("/a b/c.kitty-session"), "'/a b/c.kitty-session'");
        assert_eq!(quote_action_arg("it's"), "'it'\\''s'");
        assert_eq!(quote_action_arg("a$HOME"), "'a$$HOME'");
    }

    #[test]
    fn strips_the_extension_once() {
        assert_eq!(session_name("a.kitty-session"), "a");
        assert_eq!(session_name("a.kitty-session.kitty-session"), "a.kitty-session");
    }

    #[test]
    fn only_a_missing_match_means_no() {
        assert!(is_no_match("Error: No matching tabs for expression: session:^a$"));
        assert!(is_no_match("Error: window_id is not a recognized location in window_id:0"));
        assert!(!is_no_match("Error: Remote control is disabled"));
        assert!(!is_no_match(""));
    }
}
