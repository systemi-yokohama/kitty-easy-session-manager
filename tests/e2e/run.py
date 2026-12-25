#!/usr/bin/env python3
"""End-to-end tests: one test per scenario in openspec/specs, run in throwaway hidden kittys.

    cargo build --release && python3 tests/e2e/run.py [-k TEXT] [--report FILE]

A scenario without a test, or a test without a scenario, is a failure. Checks that go beyond the
specs are listed under "extra".
"""

from __future__ import annotations

import argparse
import re
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

sys.dont_write_bytecode = True
from harness import Kitty, Picker, is_picker, wait  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
ONE_TAB = "new_tab\nlaunch\n"
TESTS: dict[tuple[str, str], Callable[[], str]] = {}


def test(capability: str, *names: str) -> Callable[[Callable[[], str]], Callable[[], str]]:
    """Register a test; it returns what was observed."""

    def register(function: Callable[[], str]) -> Callable[[], str]:
        for name in names:
            assert (capability, name) not in TESTS, name
            TESTS[capability, name] = function
        return function

    return register


def kitty(*names: str, **options: object) -> Kitty:
    return Kitty(REPO, {f"{n}.kitty-session": ONE_TAB for n in names}, **options)  # type: ignore[arg-type]


def eq(actual: object, expected: object) -> None:
    assert actual == expected, f"expected {expected!r}, got {actual!r}"


def idle(k: Kitty) -> None:
    assert wait(lambda: all(w["at_prompt"] for w in k.windows())), "shells did not become idle"


def busy(k: Kitty) -> None:
    """Start a program in the active tab and wait until kitty sees it running."""
    tab = k.active_tab()["id"]
    k.run("sleep 987")

    def running() -> bool:
        windows = [w for t in k.tabs() if t["id"] == tab for w in t["windows"]]
        return any("987" in p["cmdline"] for w in windows for p in w["foreground_processes"])

    assert wait(running), "setup: the program did not start"


def ask_new_name(k: Kitty, name: str) -> Picker:
    p = k.picker()
    p.key("ctrl+n")
    p.expect("New session name:")
    p.enter(name)
    return p


def ask_rename(k: Kitty, old: str, new: str) -> Picker:
    p = k.picker()
    p.select(old)
    p.key("ctrl+r")
    p.expect(f"Rename '{old}' to:")
    p.enter(new)
    return p


def ask_delete(k: Kitty, name: str) -> tuple[Picker, str]:
    p = k.picker()
    p.select(name)
    p.key("ctrl+d")
    text = p.expect("[y/N]:")
    return p, text[text.rindex("Delete '"):]


def no_dialog(k: Kitty) -> None:
    time.sleep(0.5)
    dialogs = [w["cmdline"] for w in k.windows() if "Close session?" in w["cmdline"]]
    eq(dialogs, [])


def gone(k: Kitty, name: str) -> None:
    assert wait(lambda: not k.session_tabs(name)), f"{name} still has tabs"


SW = "session-switcher"
PE = "session-persistence"
TB = "session-tab-bar"
SH = "shortcut-hints"

# ── session-switcher ──────────────────────────────────────────────────────────


@test(SW, "Saved sessions are listed")
def _() -> str:
    with kitty("docker", "config") as k:
        (k.sessions / "notes.txt").write_text("")
        entries = k.picker().entries()
        eq(entries, ["[No Session]", "config", "docker"])
        return str(entries)


@test(SW, "Mixed case")
def _() -> str:
    with kitty("Zed", "apple", "Blog") as k:
        entries = k.picker().entries()
        eq(entries, ["[No Session]", "apple", "Blog", "Zed"])
        return str(entries)


@test(SW, "Entries that are not sessions")
def _() -> str:
    with kitty("a", "") as k:
        (k.sessions / "old.kitty-session").mkdir()
        p = k.picker()
        eq(p.entries(), ["[No Session]", "a"])
        assert "2/2" in p.text(), p.text()
        return "2/2 entries, neither listed"


@test(SW, "Open a saved session")
def _() -> str:
    with kitty("docker") as k:
        log = k.home / "sockets.log"
        k.wrap_kitten("", f'echo "$KITTY_LISTEN_ON" >> "{log}"')
        p = k.picker()
        p.select("docker")
        p.enter()
        p.expect_closed()
        eq(k.current_session(), "docker")
        # The picker must never reach another kitty, such as the user's own.
        eq(set(log.read_text().split()), {k.socket})
        return "in docker, picker closed"


@test(SW, "The switch does not happen")
def _() -> str:
    with kitty("docker") as k:
        k.wrap_kitten("goto_session", "exit 0")
        p = k.picker()
        p.select("docker")
        p.enter()
        p.expect("Could not open 'docker': kitty did not switch to it. Press Enter")
        p.enter()
        p.expect_list()
        eq(k.current_session(), "")
        return "message shown, picker stays"


@test(SW, "Go back to the startup tab")
def _() -> str:
    with kitty("docker") as k:
        start = k.active_tab()["id"]
        k.goto("docker")
        p = k.picker()
        p.enter()
        p.expect_closed()
        eq(k.active_tab()["id"], start)
        return "startup tab focused, picker closed"


@test(SW, "The session-less tab was closed")
def _() -> str:
    with kitty("docker") as k:
        start = k.active_tab()["id"]
        k.goto("docker")
        k.rc("close-tab", "--match", f"id:{start}")
        directory = k.home / "work"
        directory.mkdir()
        k.run(f"cd '{directory}'")
        assert wait(lambda: k.directory() == str(directory))
        p = k.picker()
        p.enter()
        p.expect_closed()
        tab = k.active_tab()
        eq([w["session_name"] for w in tab["windows"]], [""])
        assert wait(lambda: k.directory() == str(directory)), k.directory()
        assert k.match_tabs("session:^$ and not window_id:0") == [tab["id"]]
        eq(len(k.session_tabs("docker")), 1)
        return "one new tab without a session, in the same directory"


@test(SW, "A session-less tab already exists")
def _() -> str:
    with kitty("a", "b") as k:
        start = k.active_tab()["id"]
        for name in ("a", "b"):
            k.goto(name)
            p = k.picker()
            p.enter()
            p.expect_closed()
            eq(k.active_tab()["id"], start)
        eq(len(k.tabs()), 3)
        return "same tab twice, no tab added"


@test(SW, "Creation fails")
def _() -> str:
    with kitty("docker") as k:
        start = k.active_tab()["id"]
        k.goto("docker")
        k.rc("close-tab", "--match", f"id:{start}")
        k.wrap_kitten("' launch '", "echo no more tabs >&2; exit 1")
        p = k.picker()
        p.enter()
        p.expect("Could not create a tab: no more tabs Press Enter")
        p.enter()
        p.expect_list()
        return "reason shown, picker stays"


def ask_save_as(k: Kitty, name: str) -> Picker:
    p = k.picker()
    p.key("ctrl+s")
    p.expect("Save these tabs as session:")
    p.enter(name)
    return p


@test(SW, "Keep the current work", "The new session is an ordinary session")
def _() -> str:
    with kitty("docker") as k:
        k.run("echo KEEP-$((1+1))")
        busy(k)
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.tabs()) == 2)
        idle_tab = k.active_tab()["id"]
        assert wait(lambda: k.active_tab()["windows"][0]["at_prompt"])
        before = [(t["id"], t["windows"][0]["pid"]) for t in k.tabs()]
        window = k.tabs()[0]["windows"][0]["id"]
        ask_save_as(k, "work $1 日本").expect_closed()
        name = "work $1 日本"
        eq([(t["id"], t["windows"][0]["pid"]) for t in k.tabs()], before)
        eq(k.session_tabs(name), [t for t, _pid in before])
        assert "KEEP-2" in k.rc("get-text", "--match", f"id:{window}", "--extent=all").stdout
        content = k.read(name)
        assert content.count("new_tab") == 2 and "sleep 987" in content, content
        assert "kitty-esm-switcher" not in content, content
        eq(tab_bar(k), [f"\ue257 {name}", "sleep", "new tab"])
        eq(right_end(k), f"✓ Saved as {name}")
        k.goto("docker")
        p = k.picker()
        p.select(name)
        p.enter()
        p.expect_closed()
        eq((k.active_tab()["id"], k.session_tabs(name)), (idle_tab, [t for t, _pid in before]))
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs(name)) == 3)
        assert "Saved 2 " in saved(k)
        eq(k.read(name).count("new_tab"), 3)
        return "same tabs and processes, saved, ordinary afterwards"


@test(SW, "Other tabs stay as they are")
def _() -> str:
    with kitty("docker") as k:
        first = k.active_tab()["id"]
        k.goto("docker")
        docker = k.session_tabs("docker")
        k.rc("launch", "--type=os-window", "--add-to-session=!")
        assert wait(lambda: len(k.tabs()) == 3)
        other = next(t["id"] for t in k.tabs() if t["id"] not in [first, *docker])
        k.rc("focus-tab", "--match", f"id:{first}")
        p = k.picker()
        host = next(t["id"] for t in k.tabs() for w in t["windows"] if w["id"] == p.window)
        p.key("ctrl+s")
        p.expect("Save these tabs as session:")
        p.enter("work")
        p.expect_closed()
        # A hidden kitty may keep the focus in either OS window; the picker's one counts.
        inside, outside = (first, other) if host == first else (other, first)
        eq((k.session_tabs("work"), k.session_tabs("")), ([inside], [outside]))
        eq((k.session_tabs("docker"), k.read("docker")), (docker, ONE_TAB))
        return "only the tab in the picker's OS window changed"


@test(SW, "Already in a session")
def _() -> str:
    with kitty("docker") as k:
        k.goto("docker")
        p = k.picker()
        p.key("ctrl+s")
        p.expect("This tab already belongs to 'docker'. Press Enter")
        p.enter()
        p.expect_list()
        eq((k.files(), len(k.session_tabs(""))), (["docker.kitty-session"], 1))
        return "says so, nothing changed"


@test(SW, "The name cannot be used")
def _() -> str:
    with kitty("docker") as k:
        ask_save_as(k, "").expect_list()
        for name, reason in (("docker", "Session 'docker' already exists."), ("a/b", "a slash")):
            p = ask_save_as(k, name)
            p.expect(reason)
            p.enter()
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq((k.files(), k.read("docker")), (["docker.kitty-session"], ONE_TAB))
        eq(len(k.session_tabs("")), len(k.tabs()))
        return "nothing changed"


@test(SW, "The tabs cannot be saved")
def _() -> str:
    with kitty("docker") as k:
        k.sessions.chmod(0o555)
        p = ask_save_as(k, "work")
        p.expect("Could not save 'work': [Errno 13]")
        p.enter()
        p.expect_list()
        eq((k.files(), len(k.session_tabs("work"))), (["docker.kitty-session"], 0))
        return "reason shown, tabs without a session"


@test(SW, "Rename is ignored on the pseudo entry")
def _() -> str:
    with kitty("a") as k:
        p = k.picker()
        for key in ("ctrl+r", "ctrl+d"):
            p.key(key)
            time.sleep(0.4)
            eq(p.expect_list(), ["[No Session]", "a"])
            assert "to:" not in p.flat() and "[y/N]" not in p.flat(), p.text()
        eq(k.files(), ["a.kitty-session"])
        return "no prompt for ctrl-r and ctrl-d"


@test(SW, "Create a new session")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        p = ask_new_name(k, "blog")
        p.expect_closed()
        eq(k.current_session(), "blog")
        eq(k.read("blog"), ONE_TAB)
        tab = k.active_tab()
        eq([w["cmdline"] for w in tab["windows"]], [["/bin/zsh"]])
        eq([len(t["windows"]) for t in k.tabs()], [1, 1, 1])
        return "one shell tab, in blog, no overlay left behind"


@test(SW, "Name already taken")
def _() -> str:
    with kitty() as k:
        (k.sessions / "blog.kitty-session").write_text("# mine\n")
        p = ask_new_name(k, "blog")
        p.expect("Session 'blog' already exists. Press Enter")
        p.enter()
        p.expect_list()
        eq(k.read("blog"), "# mine\n")
        return "file unchanged, reason shown"


@test(SW, "Empty name")
def _() -> str:
    with kitty() as k:
        for name in ("", "   "):
            p = ask_new_name(k, name)
            eq(p.expect_list(), ["[No Session]"])
            p.key("escape")
            p.expect_closed()
        eq(k.files(), [])
        return "nothing created, list shown"


@test(SW, "Created but not opened")
def _() -> str:
    with kitty() as k:
        k.wrap_kitten("goto_session", "exit 0")
        p = ask_new_name(k, "blog")
        p.expect("Session 'blog' was created but could not be opened.")
        p.enter()
        eq(p.expect_list(), ["[No Session]", "blog"])
        return "message shown, blog listed"


@test(SW, "Name of an open session without a file")
def _() -> str:
    with kitty(startup=ONE_TAB) as k:
        eq(k.current_session(), "startup")
        p = ask_new_name(k, "startup")
        p.expect("A session named 'startup' is already open. Press Enter")
        p.enter()
        p.expect_list()
        eq(k.files(), [])
        return "refused, nothing created"


@test(SW, "Rename to a free name")
def _() -> str:
    with kitty("test") as k:
        before = [t["id"] for t in k.tabs()]
        p = ask_rename(k, "test", "scratch")
        assert wait(lambda: p.entries() == ["[No Session]", "scratch"]), p.text()
        eq(k.files(), ["scratch.kitty-session"])
        eq([t["id"] for t in k.tabs()], before)
        return "file renamed, no tab changed"


@test(SW, "Rename to an existing name")
def _() -> str:
    with kitty("test", "docker") as k:
        (k.sessions / "docker.kitty-session").write_text("# mine\n")
        p = ask_rename(k, "test", "docker")
        p.expect("'docker' already exists. Press Enter")
        eq((k.read("test"), k.read("docker")), (ONE_TAB, "# mine\n"))
        return "both files unchanged, reason shown"


@test(SW, "Rename an open session")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs("test")) == 2)
        old = k.session_tabs("test")
        p = ask_rename(k, "test", "scratch")
        p.expect("scrollback is lost. Continue? [y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "test")
        eq(k.current_session(), "scratch")
        eq(k.files(), ["scratch.kitty-session"])
        eq(k.read("scratch").count("new_tab"), 2)
        assert "kitty-esm-switcher" not in k.read("scratch")
        eq(len(k.session_tabs("scratch")), 2)
        assert not set(old) & {t["id"] for t in k.tabs()}
        return "two tabs moved to scratch, old tabs closed"


@test(SW, "Similar names are not mixed up")
def _() -> str:
    with kitty("test", "test2") as k:
        k.goto("test2")
        other = k.session_tabs("test2")
        k.goto("test")
        p = ask_rename(k, "test", "scratch")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "test")
        eq(k.read("scratch").count("new_tab"), 1)
        eq(k.session_tabs("test2"), other)
        return "test2 untouched"


@test(SW, "Warning is declined")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        tabs = k.session_tabs("test")
        for answer in ("n", ""):
            p = ask_rename(k, "test", "scratch")
            p.expect("[y/N]:")
            p.enter(answer)
            time.sleep(0.3)
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq((k.files(), k.session_tabs("test")), (["test.kitty-session"], tabs))
        return "nothing changed for n and Enter"


@test(SW, "Reopening fails")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        tabs = k.session_tabs("test")
        k.wrap_kitten("goto_session", "exit 0")
        p = ask_rename(k, "test", "scratch")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect("Could not open 'scratch'. The rename was undone and 'test' is unchanged.")
        eq((k.files(), k.session_tabs("test")), (["test.kitty-session"], tabs))
        return "rename undone, tabs open, reason shown"


@test(SW, "Invalid new name")
def _() -> str:
    with kitty("test") as k:
        p = ask_rename(k, "test", "a/b")
        p.expect("The name must not contain a slash. Press Enter")
        eq(k.files(), ["test.kitty-session"])
        return "refused with the reason"


@test(SW, "Rename an open session with a running program")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        busy(k)
        old = k.session_tabs("test")
        p = ask_rename(k, "test", "scratch")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "test")
        no_dialog(k)
        eq(k.current_session(), "scratch")
        assert not set(old) & {t["id"] for t in k.tabs()}
        assert "sleep" in k.read("scratch"), k.read("scratch")
        return "no second question, program is in the snapshot"


@test(SW, "Rename to the name of another open session")
def _() -> str:
    with kitty("test", startup=ONE_TAB) as k:
        k.goto("test")
        tabs = k.session_tabs("test")
        p = ask_rename(k, "test", "startup")
        p.expect("A session named 'startup' is already open. Press Enter")
        eq((k.files(), k.session_tabs("test")), (["test.kitty-session"], tabs))
        return "refused, nothing changed"


@test(SW, "Change only the case of a name")
def _() -> str:
    with kitty("test", "open") as k:
        p = ask_rename(k, "test", "Test")
        assert wait(lambda: p.entries() == ["[No Session]", "open", "Test"]), p.text()
        p.key("escape")
        p.expect_closed()
        k.goto("open")
        p = ask_rename(k, "open", "OPEN")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "open")
        eq(k.files(), ["OPEN.kitty-session", "Test.kitty-session"])
        eq(k.current_session(), "OPEN")
        return "works for a closed and an open session"


def save_during_close(k: Kitty) -> None:
    """Save (as cmd+s would) right before the session's windows are closed."""
    k.wrap_kitten(
        "close-window",
        f'kitten @ action kitten "{REPO}/watcher.py" save && touch "{k.home}/saved"',
    )


@test(SW, "Save during a rename")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        save_during_close(k)
        p = ask_rename(k, "test", "scratch")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "test")
        assert (k.home / "saved").exists(), "setup: no save happened"
        time.sleep(0.3)
        eq(k.files(), ["scratch.kitty-session"])
        return "the old file did not come back"


@test(SW, "Confirm deletion")
def _() -> str:
    with kitty("test", "other") as k:
        before = [t["id"] for t in k.tabs()]
        p, prompt = ask_delete(k, "test")
        eq(prompt.strip(), "Delete 'test'? [y/N]:")
        p.enter("y")
        assert wait(lambda: p.entries() == ["[No Session]", "other"]), p.text()
        eq(k.files(), ["other.kitty-session"])
        eq([t["id"] for t in k.tabs()], before)
        return "file removed, no tab changed"


@test(SW, "Delete an open session the user is not in")
def _() -> str:
    with kitty("config", "docker") as k:
        k.goto("docker")
        k.goto("config")
        p, prompt = ask_delete(k, "docker")
        eq(prompt.strip(), "Delete 'docker'? Its open tabs will be closed. [y/N]:")
        p.enter("Y")
        gone(k, "docker")
        assert wait(lambda: p.entries() == ["[No Session]", "config"]), p.text()
        eq((k.files(), k.current_session()), (["config.kitty-session"], "config"))
        return "docker closed, still in config, picker stays"


@test(SW, "Delete the current session with a previous session")
def _() -> str:
    with kitty("config", "docker") as k:
        k.goto("config")
        k.goto("docker")
        p, prompt = ask_delete(k, "docker")
        assert "moved to the previous session" in prompt, prompt
        p.enter("y")
        p.expect_closed()
        gone(k, "docker")
        eq(k.current_session(), "config")
        k.save()
        assert wait(k.notified)
        eq(k.files(), ["config.kitty-session"])
        return "in config, a later save does not bring docker back"


@test(SW, "Delete the current session without a previous session")
def _() -> str:
    with kitty("docker") as k:
        start = k.active_tab()["id"]
        k.goto("docker")
        p, _prompt = ask_delete(k, "docker")
        p.enter("y")
        p.expect_closed()
        gone(k, "docker")
        eq([t["id"] for t in k.tabs()], [start])
        return "in the session-less tab"


@test(SW, "Nowhere to go")
def _() -> str:
    with kitty("docker") as k:
        start = k.active_tab()["id"]
        k.goto("docker")
        k.rc("close-tab", "--match", f"id:{start}")
        k.action("new_tab_with_cwd")
        k.action("launch")  # a window outside the session, in a tab of the session
        assert wait(lambda: len(k.windows()) == 3)
        before = [t["id"] for t in k.tabs()]
        p = k.picker()
        p.select("docker")
        p.key("ctrl+d")
        p.expect("Cannot delete 'docker': you are in it and there is no other tab to move to.")
        eq((k.files(), [t["id"] for t in k.tabs()]), (["docker.kitty-session"], before))
        return "refused with the reason"


@test(SW, "Decline deletion")
def _() -> str:
    with kitty("test") as k:
        k.goto("test")
        tabs = k.session_tabs("test")
        for answer in ("n", ""):
            p, _prompt = ask_delete(k, "test")
            p.enter(answer)
            time.sleep(0.3)
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq((k.files(), k.session_tabs("test")), (["test.kitty-session"], tabs))
        return "kept for n and Enter"


@test(SW, "A program is running in the deleted session")
def _() -> str:
    with kitty("docker", "config") as k:
        k.goto("docker")
        busy(k)
        k.goto("config")
        p, _prompt = ask_delete(k, "docker")
        p.enter("y")
        gone(k, "docker")
        no_dialog(k)
        p.expect_list()
        k.goto("docker") if "docker.kitty-session" in k.files() else None
        eq(k.files(), ["config.kitty-session"])
        return "no second question, tabs closed"


@test(SW, "The previous session was deleted too")
def _() -> str:
    with kitty("a", "b", "c") as k:
        for name in "abc":
            k.goto(name)
        for name, landed in (("c", "b"), ("b", "a")):
            p, _prompt = ask_delete(k, name)
            p.enter("y")
            p.expect_closed()
            gone(k, name)
            eq(k.current_session(), landed)
        return "c -> b -> a"


@test(SW, "Save during a delete")
def _() -> str:
    with kitty("docker", "config") as k:
        k.goto("config")
        k.goto("docker")
        save_during_close(k)
        p, _prompt = ask_delete(k, "docker")
        p.enter("y")
        p.expect_closed()
        gone(k, "docker")
        assert (k.home / "saved").exists(), "setup: no save happened"
        time.sleep(0.3)
        eq(k.files(), ["config.kitty-session"])
        return "the file did not come back"


@test(SW, "kitty does not answer")
def _() -> str:
    with kitty("docker") as k:
        k.goto("docker")
        k.wrap_kitten("' ls '", "echo remote control is broken >&2; exit 1")
        p = k.picker()
        p.select("docker")
        p.key("ctrl+d")
        p.expect("kitty did not answer: remote control is broken Press Enter")
        p.enter()
        p.expect_list()
        p.key("escape")
        p.expect_closed()
        p = ask_rename(k, "docker", "x")
        p.expect("kitty did not answer: remote control is broken Press Enter")
        eq((k.files(), len(k.session_tabs("docker"))), (["docker.kitty-session"], 1))
        return "delete and rename refused, error shown"


@test(SW, "Escape")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        before = (k.files(), [t["id"] for t in k.tabs()])
        p = k.picker()
        p.key("escape")
        p.expect_closed()
        p = k.picker()
        p.type("no such entry")
        assert wait(lambda: "0/2" in p.text())
        p.enter()
        p.expect_closed()
        eq((k.files(), [t["id"] for t in k.tabs()]), before)
        eq(k.current_session(), "a")
        return "closed by Esc and by Enter without a match"


@test(SW, "Name with spaces")
def _() -> str:
    with kitty("a") as k:
        ask_new_name(k, "my project").expect_closed()
        eq(k.current_session(), "my project")
        k.goto("a")
        p = k.picker()
        p.select("my project")
        p.enter()
        p.expect_closed()
        eq((k.current_session(), len(k.tabs())), ("my project", 3))
        p, _prompt = ask_delete(k, "my project")
        p.enter("y")
        p.expect_closed()
        gone(k, "my project")
        eq(k.files(), ["a.kitty-session"])
        return "created, reopened and deleted"


@test(SW, "Name that would leave the sessions directory")
def _() -> str:
    with kitty() as k:
        for name in ("../evil", "a/b"):
            p = ask_new_name(k, name)
            p.expect("must not")
            p.enter()
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq(k.files(), [])
        eq(list(k.conf.glob("evil*")), [])
        return "both refused"


@test(SW, "Name that collides with the pseudo entry or the file extension")
def _() -> str:
    with kitty() as k:
        refused = {
            "[No Session]": "'[No Session]' is reserved.",
            "notes.kitty-session": "must not end with '.kitty-session'.",
            "notes.session": "must not end with '.session'.",
            "notes.kitty_session": "must not end with '.kitty_session'.",
            ".hidden": "must not start with '.'.",
            "it's": "a single quote.",
            'say "hi"': "a double quote.",
            "a\\b": "a backslash.",
        }
        for name, reason in refused.items():
            p = ask_new_name(k, name)
            p.expect(reason)
            p.enter()
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq(k.files(), [])
        return f"{len(refused)} names refused with a reason"


@test(SW, "Surrounding whitespace")
def _() -> str:
    with kitty() as k:
        ask_new_name(k, "  blog  ").expect_closed()
        eq((k.files(), k.current_session()), (["blog.kitty-session"], "blog"))
        return "blog.kitty-session"


@test(SW, "Name with a dollar sign")
def _() -> str:
    with kitty() as k:
        ask_new_name(k, "a$HOME").expect_closed()
        eq((k.files(), k.current_session()), (["a$HOME.kitty-session"], "a$HOME"))
        p = ask_rename(k, "a$HOME", "b$$c")
        p.expect("[y/N]:")
        p.enter("y")
        p.expect_closed()
        gone(k, "a$HOME")
        eq((k.files(), k.current_session()), (["b$$c.kitty-session"], "b$$c"))
        return "created, and renamed to b$$c"


@test(SW, "Names that differ only in the kind of space")
def _() -> str:
    with kitty("a b", "a　b") as k:
        k.goto("a　b")
        k.goto("a b")
        p, _prompt = ask_delete(k, "a b")
        p.enter("y")
        p.expect_closed()
        gone(k, "a b")
        eq((k.files(), k.current_session()), (["a　b.kitty-session"], "a　b"))
        return "only `a b` closed"


@test(SW, "fzf is missing")
def _() -> str:
    with kitty() as k:
        (k.bin / "fzf").unlink()
        # The usual places are searched too, so hide them from the picker.
        hide = "".join(
            f'(deny file-read* (literal "{path}/fzf"))'
            for path in ("/opt/homebrew/bin", "/usr/local/bin")
        )
        p = k.picker(
            "Could not start fzf",
            prefix=("/usr/bin/sandbox-exec", "-p", f"'(version 1)(allow default){hide}'"),
        )
        text = p.expect("Is it installed and on PATH? Press Enter to close.")
        p.enter()
        p.expect_closed()
        return text.strip()


@test(SW, "Sessions directory is unreadable")
def _() -> str:
    with kitty("a") as k:
        k.sessions.chmod(0)
        p = k.picker("Could not read the sessions directory")
        text = p.expect("Permission denied (os error 13). Press Enter to close.")
        assert "panicked" not in text
        p.enter()
        p.expect_closed()
        return "reason shown, closes on Enter"


@test(SW, "First use")
def _() -> str:
    with Kitty(REPO) as k:
        assert not k.sessions.exists()
        p = k.picker()
        eq(p.entries(), ["[No Session]"])
        p.key("ctrl+n")
        p.expect("New session name:")
        p.enter("blog")
        p.expect_closed()
        eq((k.files(), k.current_session()), (["blog.kitty-session"], "blog"))
        return "directory and session created"


# ── session-persistence ───────────────────────────────────────────────────────


def saved(k: Kitty) -> str:
    k.save()
    assert wait(k.notified), "no notification"
    return k.notified()[-1]


@test(PE, "Two sessions loaded", "Save on macOS")
def _() -> str:
    with kitty("config", "docker") as k:
        for name in ("config", "docker"):
            k.goto(name)
        directory = k.home / "work"
        directory.mkdir()
        k.run(f"cd '{directory}'")
        assert wait(lambda: k.directory() == str(directory))
        busy(k)
        note = saved(k)
        eq(note, '-e display notification "Saved 2 kitty sessions" with title "Kitty"')
        assert "set_layout_state" in k.read("config") and f"cd {directory}" in k.read("docker")
        assert '"sleep' in k.read("docker"), k.read("docker")
        return note


@test(PE, "Only session-less tabs")
def _() -> str:
    with kitty("a") as k:
        note = saved(k)
        assert "Saved 0 kitty sessions" in note, note
        eq((k.files(), k.read("a")), (["a.kitty-session"], ONE_TAB))
        return note


@test(PE, "Quit with loaded sessions", "Quit not yet confirmed")
def _() -> str:
    with kitty("docker") as k:
        k.goto("docker")
        busy(k)
        k.action("quit")
        dialog = wait(lambda: [w for w in k.windows() if "Quit kitty?" in w["cmdline"]])
        assert dialog, "kitty did not ask"
        time.sleep(0.5)
        eq((k.read("docker"), k.notified()), (ONE_TAB, []))
        k.rc("send-text", "--match", f"id:{dialog[0]['id']}", "y", check=False)
        assert wait(lambda: k.process.poll() is not None), "kitty is still running"
        assert "set_layout_state" in k.read("docker")
        return "nothing saved before the answer, saved and quit after it"


@test(PE, "Startup tabs on quit")
def _() -> str:
    with kitty() as k:
        idle(k)
        k.action("quit")
        assert wait(lambda: k.process.poll() is not None), "kitty is still running"
        eq(k.files(), [])
        return "no file created"


@test(PE, "Name with a space")
def _() -> str:
    with kitty("my project", "other") as k:
        k.goto("other")
        k.goto("my project")
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs("my project")) == 2)
        saved(k)
        eq([k.read(n).count("new_tab") for n in ("my project", "other")], [2, 1])
        return "two tabs and one tab"


@test(PE, "Similar names")
def _() -> str:
    with kitty("test", "test2") as k:
        k.goto("test")
        k.goto("test2")
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs("test2")) == 2)
        saved(k)
        eq([k.read(n).count("new_tab") for n in ("test", "test2")], [1, 2])
        return "one tab and two tabs"


@test(PE, "Name that looks like an option")
def _() -> str:
    with kitty() as k:
        names = ("-x", "-1", "--match=all")
        for name in names:
            ask_new_name(k, name).expect_closed()
        note = saved(k)
        assert "Saved 3 kitty sessions" in note, note
        for name in names:
            eq(k.read(name).count("new_tab"), 1)
            assert "set_layout_state" in k.read(name)
        idle(k)
        k.action("quit")
        assert wait(lambda: k.process.poll() is not None), "kitty is still running"
        return f"{names} saved, kitty quit"


@test(PE, "Names that differ only in the kind of space")
def _() -> str:
    with kitty("a b", "a　b") as k:
        k.goto("a b")
        k.goto("a　b")
        saved(k)
        eq([k.read(n).count("new_tab") for n in ("a b", "a　b")], [1, 1])
        return "one tab each"


@test(PE, "Notifications are unavailable")
def _() -> str:
    # Without /usr/bin on PATH there is no osascript.
    with kitty("a", path="/nonexistent") as k:
        (k.bin / "osascript").unlink()
        k.goto("a")
        idle(k)
        k.action("quit")
        assert wait(lambda: k.process.poll() is not None), "kitty is still running"
        assert "set_layout_state" in k.read("a")
        assert "Could not show a notification" in (k.home / "kitty.log").read_text()
        return "saved, kitty quit"


# ── session-tab-bar ───────────────────────────────────────────────────────────


def tab_bar(k: Kitty) -> list[str]:
    """The items of the tab bar: the session block, then the tab titles."""
    bar = k.tab_bar().partition("\ue0b6")[0]
    return [part.strip() for part in re.split("[\ue0b4\ue0b5]", bar) if part.strip()]


def right_end(k: Kitty) -> str:
    """The session button or message at the right end of the tab bar."""
    return k.tab_bar().partition("\ue0b6")[2].strip()


def pickers(k: Kitty) -> int:
    return sum(is_picker(w) for w in k.windows())


@test(TB, "Switching sessions", "Session-less tabs are hidden inside a session", "Inside a session")
def _() -> str:
    with kitty("config", "docker") as k:
        k.goto("config")
        k.action("new_tab_with_cwd")
        k.goto("docker")
        idle(k)
        bar = tab_bar(k)
        eq(bar, ["\ue257 docker", "new tab"])
        k.goto("config")
        eq(tab_bar(k), ["\ue257 config", "new tab", "new tab"])
        return " | ".join(bar)


@test(TB, "Back to session-less tabs", "Session-less tab")
def _() -> str:
    with kitty("docker") as k:
        k.goto("docker")
        k.action("new_tab_with_cwd")
        p = k.picker()
        p.enter()
        p.expect_closed()
        idle(k)
        bar = tab_bar(k)
        eq(bar, ["\ue257 no session", "new tab"])
        return " | ".join(bar)


@test(TB, "Long session name")
def _() -> str:
    name = "very-long-session-name-" * 5
    with kitty(name, columns=80) as k:
        k.goto(name)
        k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs(name)) == 2)
        idle(k)
        bar = tab_bar(k)
        assert len(bar) == 3 and bar[0].endswith("…") and len(bar[0]) <= 40, bar
        eq(bar[1:], ["new tab", "new tab"])
        return " | ".join(bar)


@test(TB, "Explicit title wins", "Foreground program", "Idle shell", "Long title")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        busy(k)
        k.action("new_tab_with_cwd")
        busy(k)
        k.rc("set-tab-title", "--match", f"id:{k.active_tab()['id']}", "logs")
        k.action("new_tab_with_cwd")
        k.rc("set-tab-title", "--match", f"id:{k.active_tab()['id']}", "x" * 30)
        k.action("new_tab_with_cwd")
        assert wait(lambda: k.active_tab()["windows"][0]["at_prompt"])
        time.sleep(0.5)
        bar = tab_bar(k)
        eq(bar[1:], ["sleep", "logs", "x" * 19 + "…", "new tab"])
        return " | ".join(bar)


BUTTON = "Sessions ⌘⇧S"


@test(TB, "The button names the shortcut", "Clicking the button", "Clicking a tab")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        first = k.active_tab()["id"]
        k.action("new_tab_with_cwd")
        assert wait(lambda: k.active_tab()["id"] != first)
        idle(k)
        bar = k.tab_bar()
        assert bar.endswith(BUTTON), bar
        k.click(bar.index("new tab"))
        assert wait(lambda: k.active_tab()["id"] == first), "the tab was not selected"
        eq(pickers(k), 0)
        k.tab_bar()
        k.click(bar.index("Sessions"))
        assert wait(lambda: pickers(k) == 1), "the picker did not open"
        eq((k.active_tab()["id"], len(k.tabs())), (first, 3))
        return bar


@test(TB, "No shortcut is mapped")
def _() -> str:
    with kitty(config="map cmd+shift+s\n") as k:
        eq(right_end(k), "Sessions")
        return right_end(k)


@test(TB, "No room for the button")
def _() -> str:
    with kitty(columns=50) as k:
        for _i in range(3):
            k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.tabs()) == 4)
        idle(k)
        bar = k.tab_bar()
        assert "Sessions" not in bar, bar
        k.click(48)
        time.sleep(1)
        eq((pickers(k), len(k.tabs())), (0, 4))
        return bar


@test(PE, "Result of a save")
def _() -> str:
    with kitty("a", "b") as k:
        k.goto("a")
        k.goto("b")
        k.save()
        eq(right_end(k), "✓ Saved 2 sessions")
        time.sleep(1.5)
        k.save()
        time.sleep(2)  # the first message's timer has fired; the second message must still be there
        eq(right_end(k), "✓ Saved 2 sessions")
        assert wait(lambda: right_end(k) == BUTTON, 5), k.tab_bar()
        return f"✓ Saved 2 sessions, then {BUTTON}"


@test(PE, "Nothing to save")
def _() -> str:
    with kitty() as k:
        k.save()
        eq(right_end(k), "No sessions to save")
        return right_end(k)


@test(PE, "The save fails")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        k.sessions.chmod(0o555)
        k.save()
        shown = right_end(k)
        assert shown.startswith("✗ Save failed: [Errno 13]") and len(shown) <= 60, shown
        return shown


@test(PE, "The tab bar is full")
def _() -> str:
    with kitty("a", columns=60) as k:
        k.goto("a")
        for _i in range(11):
            k.action("new_tab_with_cwd")
        assert wait(lambda: len(k.session_tabs("a")) == 12)
        idle(k)
        assert "Sessions" not in k.tab_bar(), k.tab_bar()
        k.save()
        shown = k.tab_bar()
        assert "✓ Saved 1 session" in shown and "a" in shown, shown
        return shown


# ── shortcut-hints ────────────────────────────────────────────────────────────

HINTS = "Rename tab ⌘⇧I   Prev / next tab ⌘⇧[ ]   New tab ⌘T   Save sessions ⌘S"


@test(SH, "Default shortcuts", "Split windows")
def _() -> str:
    with kitty(hints=True, columns=200) as k:
        eq(k.title_bars(), [HINTS])
        k.action("launch")
        assert wait(lambda: len(k.windows()) == 2)
        k.rc("resize-os-window", "--width", "200", "--height", "60", check=False)
        first, second = k.title_bars()
        assert first.startswith("title ") and second.startswith("Rename tab"), (first, second)
        return f"{HINTS} / {first}"


@test(SH, "A remapped and an unmapped action")
def _() -> str:
    with kitty(hints=True, config="map cmd+e set_tab_title\nmap cmd+s\n") as k:
        [line] = k.title_bars()
        assert line.startswith("Rename tab ⌘E") and "Save" not in line, line
        return line


@test(SH, "Narrow window")
def _() -> str:
    with kitty(hints=True, columns=50) as k:
        [line] = k.title_bars()
        eq(line, "Rename tab ⌘⇧I   Prev / next tab ⌘⇧[ ]")
        return line


# ── beyond the specs' scenarios ───────────────────────────────────────────────


@test("extra", "The tests do not use the user's home directory")
def _() -> str:
    with kitty("a") as k:
        for name in ("", "a"):  # the first shell, and one started from a session file
            if name:
                k.goto(name)
            log = k.home / f"home-{name}.log"
            k.run(f"echo $HOME $HISTFILE > '{log}'")
            assert wait(lambda: log.exists() and log.read_text()), "no output"
            eq(log.read_text().split(), [str(k.home), str(k.home / ".zsh_history")])
        return "HOME and the shell history are in the throwaway directory"


@test("extra", "A failed save blocks quitting and is reported")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        idle(k)
        k.sessions.chmod(0o555)
        k.action("quit")
        assert wait(k.notified)
        assert "Failed to save kitty sessions: [Errno 13]" in k.notified()[-1], k.notified()
        time.sleep(0.5)
        eq(k.process.poll(), None)
        return "still running, reason in the notification"


@test("extra", "A saved session is restored after a restart")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        directory = k.home / "work"
        directory.mkdir()
        k.run(f"cd '{directory}'")
        assert wait(lambda: k.directory() == str(directory))
        k.action("new_tab_with_cwd")
        busy(k)
        k.action("new_tab_with_cwd")
        k.rc("set-tab-title", "--match", f"id:{k.active_tab()['id']}", "logs")
        saved(k)
        content = k.read("a").replace(str(directory), "/private/tmp")
    with Kitty(REPO, {"a.kitty-session": content}) as k:
        p = k.picker()
        p.select("a")
        p.enter()
        p.expect_closed()

        def restored() -> bool:
            windows = [t["windows"][0] for t in k.tabs() if t["id"] in k.session_tabs("a")]
            programs = [w["foreground_processes"][:1] for w in windows]
            return (
                [p["cwd"] for ps in programs for p in ps] == ["/private/tmp"] * 3
                and any("987" in p["cmdline"] for ps in programs for p in ps)
            )

        assert wait(restored), k.tabs()
        assert "logs" in tab_bar(k), tab_bar(k)
        return "three tabs, directory, program and title"


@test("extra", "The session button works after reloading the config")
def _() -> str:
    with kitty() as k:
        for _i in range(2):
            k.rc("load-config")
        time.sleep(0.5)
        bar = k.tab_bar()
        k.click(bar.index("Sessions"))
        assert wait(lambda: pickers(k)), "the picker did not open"
        time.sleep(0.5)
        eq(pickers(k), 1)
        return "one click opens one picker"


@test("extra", "The open picker is not saved")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        k.picker()
        saved(k)
        assert "kitty-esm-switcher" not in k.read("a"), k.read("a")
        return "only the shell is in the file"


@test("extra", "A tab with a window outside the session is closed too")
def _() -> str:
    with kitty("a", "b") as k:
        k.goto("b")
        k.goto("a")
        k.action("launch")
        assert wait(lambda: len(k.active_tab()["windows"]) == 2)
        p, _prompt = ask_delete(k, "a")
        p.enter("y")
        p.expect_closed()
        assert wait(lambda: not k.match_tabs("session:^a$")), k.tabs()
        eq((k.files(), k.current_session(), len(k.tabs())), (["b.kitty-session"], "b", 2))
        return "tab closed"


@test("extra", "Unusual names work from create to delete")
def _() -> str:
    names = ["日本語 メモ", "a.b+c[1](2)", "x:y", "@x", "#1 & ~z", "*", "😀", "Café", "not", "{a};b"]
    with kitty("home") as k:
        k.goto("home")
        for name in names:
            ask_new_name(k, name).expect_closed()
            eq(k.current_session(), name)
        note = saved(k)
        assert f"Saved {len(names) + 1} " in note, note
        eq({n: k.read(n).count("new_tab") for n in names}, {n: 1 for n in names})
        for name in names:
            k.goto("home")
            p, _prompt = ask_delete(k, name)
            p.enter("y")
            gone(k, name)
            p.expect_list()
            p.key("escape")
            p.expect_closed()
        eq(k.files(), ["home.kitty-session"])
        return f"{len(names)} names"


@test("extra", "Ctrl-C at a prompt cancels")
def _() -> str:
    with kitty("a") as k:
        k.goto("a")
        tabs = k.session_tabs("a")
        p, _prompt = ask_delete(k, "a")
        p.key("ctrl+c")
        p.expect_closed()
        p = k.picker()
        p.key("ctrl+n")
        p.expect("New session name:")
        p.type("half")
        p.key("ctrl+c")
        p.expect_closed()
        eq((k.files(), k.session_tabs("a")), (["a.kitty-session"], tabs))
        return "nothing changed"


@test("extra", "HOME is not set")
def _() -> str:
    with kitty() as k:
        p = k.picker("HOME is not set. Press Enter to close.", prefix=("/usr/bin/env", "-u", "HOME"))
        p.enter()
        p.expect_closed()
        return "reason shown"


@test("extra", "The file cannot be created, renamed or removed")
def _() -> str:
    with kitty("a") as k:
        k.sessions.chmod(0o555)
        p = ask_new_name(k, "b")
        p.expect("Failed to create 'b.kitty-session': Permission denied")
        p.enter()
        p.key("escape")
        p.expect_closed()
        p = ask_rename(k, "a", "b")
        p.expect("Failed to rename 'a': Permission denied")
        p.enter()
        p.key("escape")
        p.expect_closed()
        p, _prompt = ask_delete(k, "a")
        p.enter("y")
        p.expect("Failed to delete 'a': Permission denied")
        eq(k.files(), ["a.kitty-session"])
        return "three reasons shown, file kept"


def spec_scenarios() -> set[tuple[str, str]]:
    """Scenarios of the main specs and of changes that are not archived yet."""
    specs = [*REPO.glob("openspec/specs/*/spec.md"), *REPO.glob("openspec/changes/*/specs/*/spec.md")]
    return {
        (path.parent.name, name.strip())
        for path in specs
        if "archive" not in path.parts
        for name in re.findall(r"^#### Scenario: (.+)$", path.read_text(), re.M)
    }


def run(key: tuple[str, str]) -> tuple[bool, str, float]:
    start = time.time()
    try:
        return True, TESTS[key](), time.time() - start
    except Exception as err:  # noqa: BLE001 - every failure belongs in the report
        where = traceback.extract_tb(err.__traceback__)
        line = next(f.lineno for f in reversed(where) if f.filename == __file__)
        return False, f"line {line}: {type(err).__name__}: {err}", time.time() - start


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-k", default="", help="only run tests whose name contains this text")
    parser.add_argument("-j", type=int, default=2, help="kittys to run at the same time")
    parser.add_argument("--report", type=Path, help="write a Markdown table to this file")
    args = parser.parse_args()

    failed = 0
    scenarios = spec_scenarios()
    for capability, name in sorted(scenarios - TESTS.keys()):
        print(f"FAIL {capability}: {name}: no test for this scenario")
        failed += 1
    for capability, name in sorted(k for k in TESTS.keys() - scenarios if k[0] != "extra"):
        print(f"FAIL {capability}: {name}: not in the specs")
        failed += 1

    keys = [key for key in TESTS if args.k.lower() in key[1].lower()]
    rows = []
    with ThreadPoolExecutor(args.j) as pool:
        for key, (ok, detail, seconds) in zip(keys, pool.map(run, keys)):
            failed += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {key[0]}: {key[1]} ({seconds:.1f}s): {detail}", flush=True)
            cell = " ".join(detail.split()).replace("|", "\\|")
            rows.append(f"| {key[0]} | {key[1]} | {'pass' if ok else 'FAIL'} | {cell} |")
    if args.report:
        header = ["| Capability | Scenario | Result | Observed |", "|---|---|---|---|"]
        args.report.write_text("\n".join(header + rows) + "\n")
    print(f"{len(keys)} run, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
