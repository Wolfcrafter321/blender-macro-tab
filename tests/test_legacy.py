import json
import os
import unittest

import conftest_path  # noqa: F401
from macro_tab import config, legacy

OLD = {
    "Testing": [{"name": "Test!", "program": "import testing.geomgen; testing.geomgen.run()", "description": "Test"}],
    "Testing2": {
        "buttons": [{"name": "B", "program": "print('x')"}],
        "children": {"Nested Group": {"buttons": [{"name": "N", "program": "bpy.ops.mesh.mark_seam(clear=True)"}]}},
    },
    "UV": [{"name": "Unwrap", "program": "bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=0.01)", "description": "Test"}],
    "Rig Util": [
        {"name": "Set to Deform", "program": "import testing.SetNotToDeform; testing.SetNotToDeform.run(True)"},
        {"name": "Set not to Deform", "program": "import testing.SetNotToDeform; testing.SetNotToDeform.run(False)"},
        {"name": "Clear VG", "program": "import RigUtil.rig_util; RigUtil.rig_util.clear_all_vertex_groups()", "description": "選択した全メッシュの頂点グループをすべて削除"},
        {"name": "Evil", "program": "import os; os.system('calc')"},
    ],
    "Anim Util": [
        {"name": "Bake", "program": "import AnimUtil.anim_util; AnimUtil.anim_util.bake_animation_to_named_clip()"},
    ],
}


class LegacyTests(unittest.TestCase):
    def test_convert_old_config(self):
        new, notes = legacy.convert(OLD)
        by_label = {i["label"]: i for i in new["items"]}
        self.assertEqual(by_label["Set to Deform"]["args"], {"deform": True})
        self.assertEqual(by_label["Set not to Deform"]["args"], {"deform": False})
        self.assertEqual(by_label["Unwrap"]["operator"], "uv.unwrap")
        self.assertEqual(by_label["Unwrap"]["args"], {"method": "ANGLE_BASED", "margin": 0.01})
        self.assertNotIn("description", by_label["Unwrap"])  # the old placeholder "Test" is dropped
        self.assertEqual(by_label["Clear VG"]["description"], "選択した全メッシュの頂点グループをすべて削除")
        self.assertEqual(by_label["Bake"]["context"], "INVOKE_DEFAULT")
        self.assertEqual(by_label["N"]["category"], "Testing2/Nested Group")
        self.assertNotIn("Test!", by_label)
        self.assertNotIn("Evil", by_label)
        self.assertNotIn("B", by_label)
        self.assertEqual(len(notes), 3)  # geomgen, print, os.system

    def test_converted_config_is_valid(self):
        new, _ = legacy.convert(OLD)
        cfg = config.normalize(new)
        self.assertEqual([p for p in cfg.problems if p.level == "error"], [])
        self.assertEqual(len(cfg.items), len(new["items"]))

    def test_never_executes(self):
        operator, _, _, note = legacy.convert_program("__import__('os').system('calc')")
        self.assertIsNone(operator)
        self.assertTrue(note)

    def test_real_old_file_fixture(self):
        old_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "legacy_MacroTab.json")
        with open(old_file, encoding="utf-8") as handle:
            data = json.load(handle)
        new, notes = legacy.convert(data)
        cfg = config.normalize(new)
        self.assertEqual([p for p in cfg.problems if p.level == "error"], [])
        self.assertGreater(len(cfg.items), 10)


if __name__ == "__main__":
    unittest.main()
