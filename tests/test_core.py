import os
import tempfile
import unittest
from datetime import datetime

import conftest_path  # noqa: F401
from macro_tab import config, jsonc, paths, state


class JsoncTests(unittest.TestCase):
    def test_comments_and_trailing_commas(self):
        text = '{ // one\n "a": [1, 2, /* x */ 3,], "b": "//not a comment", }'
        self.assertEqual(jsonc.loads(text), {"a": [1, 2, 3], "b": "//not a comment"})

    def test_comma_inside_string_kept(self):
        self.assertEqual(jsonc.loads('{"a": "x,]"}'), {"a": "x,]"})

    def test_error_has_position(self):
        with self.assertRaises(ValueError) as caught:
            jsonc.loads('{\n "a": }')
        self.assertIn("line 2", str(caught.exception))

    def test_unclosed_comment(self):
        with self.assertRaises(ValueError):
            jsonc.loads("{} /* never closed")

    def test_bom(self):
        self.assertEqual(jsonc.loads("\ufeff{}"), {})


def block(**kw):
    base = {"id": "a", "type": "button", "operator": "uv.unwrap"}
    base.update(kw)
    return base


class ConfigTests(unittest.TestCase):
    def parse(self, data):
        return config.normalize(data)

    def test_valid_button(self):
        cfg = self.parse({"items": [block(args={"margin": 0.01}, label={"en": "A", "ja": "あ"}, category="UV")]})
        self.assertEqual(len(cfg.items), 1)
        self.assertEqual(cfg.items[0]["context"], "EXEC_DEFAULT")
        self.assertEqual(cfg.problems, ())

    def test_broken_block_dropped_others_kept(self):
        cfg = self.parse({"items": [block(id="ok"), {"id": "bad", "type": "button"}, {"id": "x", "type": "nope"}, block(id="ok2")]})
        self.assertEqual([i["id"] for i in cfg.items], ["ok", "ok2"])
        self.assertEqual(len([p for p in cfg.problems if p.level == "error"]), 2)

    def test_duplicate_id(self):
        cfg = self.parse({"items": [block(), block()]})
        self.assertEqual(len(cfg.items), 1)
        self.assertTrue(any("already used" in p.message for p in cfg.problems))

    def test_both_operator_and_script_is_error(self):
        cfg = self.parse({"items": [block(script="x.py")]})
        self.assertEqual(cfg.items, ())

    def test_bad_operator_name(self):
        for bad in ("unwrap", "UV.unwrap", "uv.unwrap()", "os.system('x')", 5):
            self.assertEqual(self.parse({"items": [block(operator=bad)]}).items, (), bad)

    def test_args_must_be_plain_values(self):
        self.assertEqual(self.parse({"items": [block(args={"a": {"b": 1}})]}).items, ())
        self.assertEqual(self.parse({"items": [block(args={"1bad": 1})]}).items, ())
        self.assertEqual(len(self.parse({"items": [block(args={"v": [1, 2, 3]})]}).items), 1)

    def test_prop_path(self):
        ok = {"id": "p", "type": "prop", "path": "scene.render.film_transparent"}
        self.assertEqual(len(self.parse({"items": [ok]}).items), 1)
        for bad in ("scene", "scene..x", "scene.__class__ ", "a.b-c", 3):
            self.assertEqual(self.parse({"items": [dict(ok, path=bad)]}).items, (), bad)

    def test_spacer_and_splitter_do_not_count(self):
        cfg = self.parse({"items": [block(), {"id": "s", "type": "splitter"}, {"id": "g", "type": "spacer", "size": "large"}]})
        self.assertEqual(config.count_features(cfg.items), 1)

    def test_bad_spacer_size_warns(self):
        cfg = self.parse({"items": [{"id": "g", "type": "spacer", "size": "huge"}]})
        self.assertEqual(cfg.items[0]["size"], "medium")
        self.assertEqual(cfg.problems[0].level, "warning")

    def test_unknown_key_warns_not_drops(self):
        cfg = self.parse({"items": [block(colour="red")]})
        self.assertEqual(len(cfg.items), 1)
        self.assertTrue(any("colour" in p.message for p in cfg.problems))

    def test_legacy_format_is_detected(self):
        cfg = self.parse({"UV": [{"name": "x", "program": "print(1)"}]})
        self.assertEqual(cfg.items, ())
        self.assertIn("old format", cfg.problems[0].message)

    def test_top_level_not_object(self):
        self.assertTrue(self.parse([]).problems)

    def test_parse_text_reports_syntax_error(self):
        cfg = config.parse_text("{ nope")
        self.assertEqual(cfg.items, ())
        self.assertEqual(cfg.problems[0].where, "file")

    def test_lists_and_select(self):
        data = {"items": [block(id="a"), block(id="b", enabled=False), block(id="c")],
                "lists": [{"id": "L", "label": "L", "items": ["c", "a", "b", "missing"]}]}
        cfg = self.parse(data)
        self.assertEqual([i["id"] for i in config.select_items(cfg)], ["a", "c"])
        self.assertEqual([i["id"] for i in config.select_items(cfg, "L")], ["c", "a"])
        self.assertEqual([i["id"] for i in config.select_items(cfg, "unknown")], ["a", "c"])
        self.assertTrue(any("missing" in p.message for p in cfg.problems))

    def test_reserved_list_id(self):
        cfg = self.parse({"items": [], "lists": [{"id": "__all__"}]})
        self.assertEqual(cfg.lists, ())

    def test_resolve_text(self):
        self.assertEqual(config.resolve_text("x", "ja_JP"), "x")
        self.assertEqual(config.resolve_text({"en": "E", "ja": "J"}, "ja_JP"), "J")
        self.assertEqual(config.resolve_text({"en": "E", "ja": "J"}, "fr_FR"), "E")
        self.assertEqual(config.resolve_text({"ja": "J"}, "fr_FR"), "J")
        self.assertEqual(config.resolve_text(None, "en", "fb"), "fb")

    def test_build_tree(self):
        blocks = [block(id="1"), block(id="2", category="Rig"), block(id="3", category="Rig/Con"),
                  block(id="4", category="Rig"), block(id="5")]
        blocks = [dict(b, category=b.get("category")) for b in blocks]
        tree = config.build_tree(blocks)
        self.assertEqual([getattr(e, "path", None) or e["id"] for e in tree], ["1", "Rig", "5"])
        rig = tree[1]
        self.assertEqual([getattr(e, "path", None) or e["id"] for e in rig.children], ["2", "Rig/Con", "4"])


class PathsAndStateTests(unittest.TestCase):
    def test_config_path_priority(self):
        old = os.environ.get(paths.ENV_CONFIG)
        try:
            os.environ[paths.ENV_CONFIG] = os.path.join(tempfile.gettempdir(), "env.json")
            self.assertTrue(paths.config_path("").endswith("env.json"))
            self.assertTrue(paths.config_path(os.path.join(tempfile.gettempdir(), "pref.json")).endswith("pref.json"))
            del os.environ[paths.ENV_CONFIG]
            default = paths.config_path("")
            self.assertTrue(default.endswith(os.path.join(".blender-macro-tab", "MacroTab.json")))
        finally:
            if old is not None:
                os.environ[paths.ENV_CONFIG] = old

    def test_state_roundtrip_and_corruption(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg_file = os.path.join(folder, "MacroTab.json")
            self.assertEqual(state.load(cfg_file), {"collapsed": {}, "list": None, "language": "auto"})
            self.assertTrue(state.save(cfg_file, {"collapsed": {"Rig": True}, "list": "rigging", "language": "ja"}))
            self.assertEqual(state.load(cfg_file), {"collapsed": {"Rig": True}, "list": "rigging", "language": "ja"})
            with open(paths.state_path(cfg_file), "w", encoding="utf-8") as handle:
                handle.write("{ broken")
            self.assertEqual(state.load(cfg_file), {"collapsed": {}, "list": None, "language": "auto"})

    def test_ai_text_starts_with_room_for_the_users_request(self):
        package = os.path.join(conftest_path.ROOT, "macro_tab")
        for lang, head in (("ja", "【私の希望】"), ("en", "[MY REQUEST]")):
            text = paths.ai_guide_text(package, lang, "C:/x/MacroTab.json")
            self.assertTrue(text.startswith(head), lang)
            first_blank = text.split("\n\n\n", 1)
            self.assertEqual(len(first_blank), 2, lang)          # blank lines to type in
            self.assertLess(text.index("C:/x/MacroTab.json"), text.index("Macro Tab:"), lang)
            self.assertIn("MacroTab.json", text)

    def test_unknown_language_falls_back_to_auto(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg_file = os.path.join(folder, "MacroTab.json")
            state.save(cfg_file, {"collapsed": {}, "list": None, "language": "klingon"})
            self.assertEqual(state.load(cfg_file)["language"], "auto")

    def test_reset_keeps_backup(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg_file = os.path.join(folder, "MacroTab.json")
            self.assertIsNone(state.reset_config(cfg_file, "{}", datetime(2026, 1, 2, 3, 4, 5)))
            with open(cfg_file, "w", encoding="utf-8") as handle:
                handle.write("mine")
            backup = state.reset_config(cfg_file, '{"items": []}', datetime(2026, 1, 2, 3, 4, 5))
            self.assertTrue(backup.endswith("MacroTab.backup-20260102-030405.json"))
            self.assertEqual(paths.read_text(backup), "mine")
            self.assertEqual(paths.read_text(cfg_file), '{"items": []}')


if __name__ == "__main__":
    unittest.main()
