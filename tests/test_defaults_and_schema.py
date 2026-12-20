import json
import os
import re
import unittest

import conftest_path  # noqa: F401
from macro_tab import builtins, config, kinds, paths, translations

ROOT = conftest_path.ROOT
DEFAULTS = os.path.join(ROOT, "macro_tab", "defaults", "MacroTab.json")
SCHEMA = os.path.join(ROOT, "schemas", "macro-tab.schema.json")
# Blender's own operators the defaults use (verified to exist in tests/blender/run_blender_tests.py)
BLENDER_OPERATORS_IN_DEFAULTS = {"uv.unwrap", "mesh.mark_seam"}


class DefaultsTests(unittest.TestCase):
    def setUp(self):
        self.cfg = config.parse_text(paths.read_text(DEFAULTS))

    def test_defaults_have_no_problems(self):
        self.assertEqual(self.cfg.problems, ())

    def test_defaults_use_only_known_operators(self):
        known = set(builtins.BUILTIN_IDNAMES) | BLENDER_OPERATORS_IN_DEFAULTS
        for item in self.cfg.items:
            if "operator" in item:
                self.assertIn(item["operator"], known, item["id"])

    def test_every_builtin_is_offered_in_defaults(self):
        used = {i["operator"] for i in self.cfg.items if "operator" in i}
        self.assertEqual(set(builtins.BUILTIN_IDNAMES) - used, set())

    def test_lists_reference_existing_blocks(self):
        self.assertTrue(self.cfg.lists)
        self.assertFalse([p for p in self.cfg.problems if "was not found" in p.message])

    def test_hidden_script_example_is_disabled(self):
        example = [i for i in self.cfg.items if "script" in i]
        self.assertTrue(example)
        self.assertTrue(all(not i["enabled"] for i in example))

    def test_default_text_parses_in_both_languages(self):
        package = os.path.join(ROOT, "macro_tab")
        for lang in ("en", "ja"):
            cfg = config.parse_text(paths.defaults_text(package, lang))
            self.assertEqual(cfg.problems, (), lang)
            self.assertEqual(len(cfg.items), len(self.cfg.items))
        self.assertNotEqual(paths.defaults_text(package, "ja"), paths.defaults_text(package, "en"))
        self.assertIn("AI_GUIDE.ja.md", paths.defaults_text(package, "ja"))
        self.assertIn("AI_GUIDE.md", paths.defaults_text(package, "en"))

    def test_labels_localized_for_ja_and_en(self):
        for item in self.cfg.items:
            label = item.get("label")
            if isinstance(label, dict):
                self.assertTrue({"en", "ja"} <= set(label), item["id"])


class SchemaTests(unittest.TestCase):
    def setUp(self):
        with open(SCHEMA, encoding="utf-8") as handle:
            self.schema = json.load(handle)

    def test_schema_covers_every_kind(self):
        defs = self.schema["definitions"]
        for name, spec in kinds.KINDS.items():
            self.assertIn(name, defs)
            allowed = set(defs[name]["properties"])
            self.assertEqual(allowed, set(kinds.COMMON_KEYS) | set(spec.keys), name)
            self.assertEqual(defs[name]["properties"]["type"], {"const": name})
        refs = {entry["$ref"].split("/")[-1] for entry in self.schema["properties"]["items"]["items"]["oneOf"]}
        self.assertEqual(refs, set(kinds.KINDS))

    def test_schema_patterns_match_code(self):
        defs = self.schema["definitions"]
        self.assertEqual(defs["id"]["pattern"], kinds.ID_RE.pattern)
        self.assertEqual(defs["button"]["properties"]["operator"]["pattern"], kinds.OPERATOR_RE.pattern)
        self.assertEqual(set(defs["button"]["properties"]["context"]["enum"]), set(kinds.CONTEXTS))
        self.assertEqual(set(defs["spacer"]["properties"]["size"]["enum"]), set(kinds.SPACER_SIZES))

    def test_ai_guide_examples_parse(self):
        for name in ("AI_GUIDE.md", "AI_GUIDE.ja.md"):
            guide = paths.read_text(os.path.join(ROOT, "macro_tab", name))
            snippets = re.findall(r"```jsonc\n(.*?)```", guide, re.S)
            self.assertGreater(len(snippets), 4, name)
            for number, snippet in enumerate(snippets):
                cfg = config.parse_text(snippet)
                self.assertEqual([p for p in cfg.problems if p.level == "error" and "was not found" not in p.message], [],
                                 f"{name} snippet {number}")

    def test_both_ai_guides_cover_the_same_things(self):
        en = paths.read_text(os.path.join(ROOT, "macro_tab", "AI_GUIDE.md"))
        ja = paths.read_text(os.path.join(ROOT, "macro_tab", "AI_GUIDE.ja.md"))
        for idname in builtins.BUILTIN_IDNAMES:
            self.assertIn(idname, en, idname)
            self.assertIn(idname, ja, idname)
        for kind in kinds.KINDS:
            self.assertIn(f'"{kind}"', en)
            self.assertIn(f'"{kind}"', ja)
        self.assertEqual(len(re.findall(r"```jsonc", en)), len(re.findall(r"```jsonc", ja)))
        self.assertIn("Reply to the user in English", en)
        self.assertIn("日本語で行う", ja)


class TranslationTests(unittest.TestCase):
    def test_every_builtin_has_a_japanese_description(self):
        self.assertEqual(set(translations.DESCRIPTION_JA), set(builtins.BUILTIN_IDNAMES))

    def test_tr(self):
        self.assertEqual(translations.tr("All blocks", "ja"), "すべてのブロック")
        self.assertEqual(translations.tr("All blocks", "en"), "All blocks")
        self.assertEqual(translations.tr("never translated", "ja"), "never translated")
        self.assertIsNone(translations.description("macro_tab.set_deform", "en"))
        self.assertTrue(translations.description("macro_tab.set_deform", "ja"))

    def test_no_empty_translations(self):
        self.assertTrue(all(k and v for k, v in translations.TEXT_JA.items()))


if __name__ == "__main__":
    unittest.main()
