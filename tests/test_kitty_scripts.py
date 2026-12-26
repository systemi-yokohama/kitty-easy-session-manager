"""Unit tests for watcher.py and tab_bar.py. Run: python3 -m unittest discover tests

kitty's modules exist only inside kitty, so the few names used are replaced by stand-ins.
"""

import re
import runpy
import sys
import tempfile
import types
import unicodedata
import unittest
from pathlib import Path
from typing import NamedTuple
from unittest import mock

REPO = Path(__file__).resolve().parent.parent


def wcswidth(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def load(name: str) -> dict:
    def module(path: str, **names: object) -> types.ModuleType:
        result = types.ModuleType(path)
        result.__dict__.update(names)
        return result

    stubs = {
        "kittens": module("kittens"),
        "kittens.tui": module("kittens.tui"),
        "kittens.tui.handler": module(
            "kittens.tui.handler", result_handler=lambda **_: lambda function: function
        ),
        "kitty": module("kitty"),
        "kitty.boss": module("kitty.boss", Boss=object),
        "kitty.window": module("kitty.window", Window=object),
        "kitty.fast_data_types": module(
            "kitty.fast_data_types",
            Screen=object, get_boss=None, get_options=None, wcswidth=wcswidth,
            GLFW_MOUSE_BUTTON_LEFT=0, GLFW_PRESS=1, GLFW_RELEASE=0,
            GLFW_MOD_SHIFT=1, GLFW_MOD_ALT=2, GLFW_MOD_CONTROL=4, GLFW_MOD_SUPER=8,
            add_timer=mock.Mock(return_value=1),
        ),
        "kitty.tab_bar": module(
            "kitty.tab_bar",
            DrawData=object, ExtraData=object, TabBarData=object,
            as_rgb=None, draw_tab_with_powerline=None,
        ),
        "kitty.tabs": module("kitty.tabs", TabManager=mock.Mock()),
    }
    with mock.patch.dict(sys.modules, stubs):
        return runpy.run_path(str(REPO / name))


class Trigger(NamedTuple):
    mods: int
    key: int


class Watcher(unittest.TestCase):
    def setUp(self) -> None:
        self.watcher = load("watcher.py")

    def test_match_is_one_token_and_matches_only_that_name(self) -> None:
        names = ["a b", "a\u3000b", "ab", "a.b", "a-b", "a(b)", 'a"b', "日本 語", "😀", "-x", "a$b"]
        for name in names:
            expression = self.watcher["session_match"](name)
            self.assertNotRegex(expression, r'[\s"()]')
            pattern = expression.removeprefix("session:")
            self.assertEqual([n for n in names if re.search(pattern, n)], [name])

    def test_every_named_session_is_saved_to_an_absolute_path(self) -> None:
        boss = mock.Mock(all_loaded_session_names=["-x", "", "a b", "-x"])
        self.assertEqual(self.watcher["save_all_sessions"](boss), 2)
        paths = [call.args[-1] for call in boss.save_as_session.call_args_list]
        directory = self.watcher["sessions_dir"]
        self.assertEqual(
            paths, [f"{directory}/-x.kitty-session", f"{directory}/a b.kitty-session"]
        )

    def test_quit_is_aborted_only_when_saving_fails(self) -> None:
        boss = mock.Mock(all_loaded_session_names=["a"])
        with mock.patch("subprocess.Popen", side_effect=FileNotFoundError("osascript")):
            data = {"confirmed": True}
            self.watcher["on_quit"](boss, None, data)
            self.assertNotIn("aborted", data)
            boss.save_as_session.side_effect = PermissionError("denied")
            self.watcher["on_quit"](boss, None, data)
            self.assertTrue(data["aborted"])

    def save_as(self, name: str, **boss_options: object) -> tuple[list, Exception | None]:
        def item(session: str, windows: tuple = ()) -> mock.MagicMock:
            result = mock.MagicMock(created_in_session_name=session)
            result.__iter__.side_effect = lambda: iter(windows)
            return result

        windows = [item(""), item("other"), item("a"), item("")]
        picker = windows[3]
        picker.id = 1
        tabs = [item("", (windows[0], windows[1], picker)), item("a", (windows[2],))]
        tabs[0].tab_manager_ref.return_value = tabs
        picker.tabref.return_value, windows[2].tabref.return_value = tabs
        boss = mock.Mock(window_id_map={1: picker, 3: windows[2]}, **boss_options)
        session = types.ModuleType("kitty.session")
        session.append_to_session_history = mock.Mock()
        session.seen_session_paths = {}
        error = None
        with mock.patch.dict(sys.modules, {"kitty.session": session}):
            try:
                self.watcher["save_tabs_as_session"](boss, 3 if name == "in a" else 1, name)
            except Exception as err:
                error = err
        return [i.created_in_session_name for i in tabs + windows], error

    def test_saving_tabs_changes_only_those_without_a_session(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            sessions = Path(directory)
            self.watcher["save_session"].__globals__["sessions_dir"] = sessions

            def write(*args: str) -> None:
                Path(args[-1]).write_text("")

            names, error = self.save_as("new", save_as_session=write)
            self.assertEqual((names, error), (["new", "a", "new", "other", "a", ""], None))
            unchanged = ["", "a", "", "other", "a", ""]
            for name, options in (
                ("new", {}),  # exists now
                ("in a", {}),
                ("b", {"save_as_session": mock.Mock(side_effect=PermissionError("denied"))}),
                ("c", {}),  # kitty writes nothing
            ):
                names, error = self.save_as(name, **options)
                self.assertEqual(names, unchanged)
                self.assertIsNotNone(error, name)

    def test_nothing_is_saved_before_the_quit_is_confirmed(self) -> None:
        boss = mock.Mock(all_loaded_session_names=["a"])
        self.watcher["on_quit"](boss, None, {"confirmed": False})
        boss.save_as_session.assert_not_called()


    def test_a_message_that_cannot_be_shown_does_not_fail_the_save(self) -> None:
        boss = mock.Mock(all_loaded_session_names=["a"], all_tab_managers=None)
        with mock.patch("subprocess.Popen") as notification:
            data = {"confirmed": True}
            self.watcher["on_quit"](boss, None, data)
        self.assertNotIn("aborted", data)
        notification.assert_called_once()


class Shortcuts(unittest.TestCase):
    def find(
        self, mappings: list[tuple[int, str, str]], *actions: str, in_menus: dict | None = None
    ) -> object:
        keymap: dict = {}
        for mods, key, action in mappings:
            keymap.setdefault(Trigger(mods, ord(key)), []).append(
                types.SimpleNamespace(definition=action, is_suitable_for_global_shortcut=True)
            )
        options = types.SimpleNamespace(keyboard_modes={"": types.SimpleNamespace(keymap=keymap)})
        boss = types.SimpleNamespace(mappings=types.SimpleNamespace(global_shortcuts=in_menus or {}))
        shortcut = load("shortcuts.py")["shortcut"]
        shortcut.__globals__.update(get_boss=lambda: boss, get_options=lambda: options)
        return shortcut(*actions)

    def test_symbols_and_preference_for_cmd(self) -> None:
        mappings = [(9, "i", "set_tab_title"), (5, "t", "set_tab_title"), (15, "x", "quit")]
        self.assertEqual(self.find(mappings, "set_tab_title"), ("⌘⇧", "I"))
        self.assertEqual(self.find(mappings, "quit"), ("⌃⌥⌘⇧", "X"))
        self.assertIsNone(self.find(mappings, "new_tab"))

    def test_the_last_definition_of_a_key_counts(self) -> None:
        mappings = [(8, "t", "new_tab"), (5, "t", "new_tab"), (8, "t", "new_tab_with_cwd")]
        self.assertEqual(self.find(mappings, "new_tab"), ("⌃⇧", "T"))
        self.assertEqual(self.find(mappings, "new_tab", "new_tab_with_cwd"), ("⌘", "T"))

    def test_shortcuts_in_the_macos_menus_are_found(self) -> None:
        in_menus = {"new_tab": Trigger(8, ord("t"))}
        found = self.find([(5, "t", "new_tab")], "new_tab", in_menus=in_menus)
        self.assertEqual(found, ("⌘", "T"))

    def test_scripts_are_found_by_file_name(self) -> None:
        mappings = [(9, "s", "launch --type=overlay /x/kitty-esm-switcher")]
        self.assertEqual(self.find(mappings, "kitty-esm-switcher"), ("⌘⇧", "S"))

    def test_keys_without_a_character_are_skipped(self) -> None:
        self.assertIsNone(self.find([(4, "\ue002", "next_tab")], "next_tab"))


class TabBar(unittest.TestCase):
    def test_titles_are_cut_by_display_width(self) -> None:
        truncate = load("tab_bar.py")["_truncate"]
        self.assertEqual(truncate("a" * 20, 20), "a" * 20)
        self.assertEqual(truncate("a" * 21, 20), "a" * 19 + "…")
        self.assertEqual(truncate("あ" * 11, 20), "あ" * 9 + "…")
        self.assertEqual(truncate("abc", 1), "…")


if __name__ == "__main__":
    unittest.main()
