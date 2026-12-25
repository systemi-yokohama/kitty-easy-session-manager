"""Unit tests for watcher.py and tab_bar.py. Run: python3 -m unittest discover tests

kitty's modules exist only inside kitty, so the few names used are replaced by stand-ins.
"""

import re
import runpy
import sys
import types
import unicodedata
import unittest
from pathlib import Path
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
        ),
        "kitty.tab_bar": module(
            "kitty.tab_bar",
            DrawData=object, ExtraData=object, TabBarData=object,
            as_rgb=None, draw_tab_with_powerline=None,
        ),
    }
    with mock.patch.dict(sys.modules, stubs):
        return runpy.run_path(str(REPO / name))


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

    def test_nothing_is_saved_before_the_quit_is_confirmed(self) -> None:
        boss = mock.Mock(all_loaded_session_names=["a"])
        self.watcher["on_quit"](boss, None, {"confirmed": False})
        boss.save_as_session.assert_not_called()


class TabBar(unittest.TestCase):
    def test_titles_are_cut_by_display_width(self) -> None:
        truncate = load("tab_bar.py")["_truncate"]
        self.assertEqual(truncate("a" * 20, 20), "a" * 20)
        self.assertEqual(truncate("a" * 21, 20), "a" * 19 + "…")
        self.assertEqual(truncate("あ" * 11, 20), "あ" * 9 + "…")
        self.assertEqual(truncate("abc", 1), "…")


if __name__ == "__main__":
    unittest.main()
