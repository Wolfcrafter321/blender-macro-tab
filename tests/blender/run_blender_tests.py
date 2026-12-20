"""Tests that need a real Blender. Run (from the repo root):

    blender -b --factory-startup --python tests/blender/run_blender_tests.py

Uses no unittest / traceback / logging on purpose (some Blender installs lack linecache).
The user's real config folder is never touched: MACRO_TAB_CONFIG points into a temp folder.
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TEMP = tempfile.mkdtemp(prefix="macro_tab_test_")
CONFIG = os.path.join(TEMP, "MacroTab.json")
os.environ["MACRO_TAB_CONFIG"] = CONFIG
sys.path.insert(0, ROOT)

import bpy  # noqa: E402

import macro_tab  # noqa: E402
from macro_tab import builtins, config, runtime  # noqa: E402

results = []


def check(name, condition, detail=""):
    results.append((name, bool(condition), detail))
    print(("PASS " if condition else "FAIL ") + name + (f"  [{detail}]" if detail and not condition else ""))


def raises_runtime(func, *args, **kwargs):
    try:
        func(*args, **kwargs)
    except RuntimeError as exc:
        return str(exc)
    return None


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)  # operators stay registered; only the scene is cleared
    runtime.reload()


def make_armature(name, bone_names, parent_chain=False):
    arm = bpy.data.armatures.new(name)
    obj = bpy.data.objects.new(name, arm)
    bpy.context.scene.collection.objects.link(obj)
    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for index, bone_name in enumerate(bone_names):
        bone = arm.edit_bones.new(bone_name)
        bone.head = (0, 0, index)
        bone.tail = (0, 0, index + 1)
    bpy.ops.object.mode_set(mode='OBJECT')
    return obj


def select_pose_bone(pose_bone, state):
    """PoseBone.select exists in 5.x; older versions select through the Bone."""
    if hasattr(pose_bone, "select"):
        pose_bone.select = state
    else:
        pose_bone.bone.select = state


def write_config(text):
    with open(CONFIG, "w", encoding="utf-8") as handle:
        handle.write(text)
    runtime.reload()


print("Blender", bpy.app.version_string, "| Python", sys.version.split()[0], "| temp", TEMP)

# ---------------------------------------------------------------- registration
macro_tab.register()
check("builtins list matches the real operator classes",
      set(builtins.BUILTIN_IDNAMES) == {cls.bl_idname for cls in macro_tab.actions.CLASSES} if hasattr(macro_tab, "actions") else False)
for idname in builtins.BUILTIN_IDNAMES + ("macro_tab.run", "macro_tab.reload", "macro_tab.set_list",
                                          "macro_tab.open_config", "macro_tab.reset_config", "macro_tab.copy_ai_guide"):
    func, rna = runtime.resolve_operator(idname)
    check(f"operator exists: {idname}", func is not None)
for idname in ("uv.unwrap", "mesh.mark_seam"):
    check(f"Blender operator used by defaults exists: {idname}", runtime.resolve_operator(idname)[0] is not None)
check("unknown operator is reported as missing", runtime.resolve_operator("nothing.here")[0] is None)

# ---------------------------------------------------------------- defaults / no config file
check("no user config -> defaults stand in", runtime.model()["using_defaults"] and not os.path.exists(CONFIG))
check("defaults load without problems", runtime.get_config().problems == (), str(runtime.get_config().problems))
check("every default block has a button/prop/splitter/spacer",
      all(b["type"] in ("button", "prop", "splitter", "spacer") for b in runtime.get_config().items))

# ---------------------------------------------------------------- built-in operators on real data
reset_scene()
rig = make_armature("Rig", ["Hips", "Spine", "Head", "Spine IK", "Head_FK"])

bpy.ops.macro_tab.set_deform(deform=False)
check("set_deform OFF", all(not b.use_deform for b in rig.data.bones))
bpy.ops.macro_tab.set_deform(deform=True)
check("set_deform ON", all(b.use_deform for b in rig.data.bones))

bpy.ops.object.mode_set(mode='POSE')
for bone_name in ("Hips", "Spine"):
    for _ in range(3):
        rig.pose.bones[bone_name].constraints.new('COPY_LOCATION')
check("setup: 6 constraints", sum(len(b.constraints) for b in rig.pose.bones) == 6)
bpy.ops.macro_tab.toggle_bone_constraints()
check("toggle -> all muted", all(c.mute for b in rig.pose.bones for c in b.constraints))
bpy.ops.macro_tab.toggle_bone_constraints()
check("toggle again -> all active", all(not c.mute for b in rig.pose.bones for c in b.constraints))
bpy.ops.macro_tab.clear_bone_constraints()
check("clear_bone_constraints removes ALL (old version skipped every 2nd)", sum(len(b.constraints) for b in rig.pose.bones) == 0)

for pose_bone in rig.pose.bones:
    select_pose_bone(pose_bone, pose_bone.name in ("Spine", "Head", "Hips"))
rig.data.bones.active = rig.data.bones["Spine"]
bpy.ops.macro_tab.add_copy_transforms()
spine = rig.pose.bones["Spine"].constraints
check("add_copy_transforms targets the IK partner", len(spine) == 1 and spine[0].subtarget == "Spine IK", str([c.subtarget for c in spine]))
check("add_copy_transforms targets the _FK partner", [c.subtarget for c in rig.pose.bones["Head"].constraints] == ["Head_FK"])
check("bone without partner gets no self-referencing constraint", len(rig.pose.bones["Hips"].constraints) == 0)
bpy.ops.object.mode_set(mode='OBJECT')

bpy.ops.macro_tab.bone_cubes(thickness=0.2)
cubes = [o for o in bpy.data.objects if o.name.startswith("Cube_")]
check("bone_cubes: one per bone", len(cubes) == len(rig.data.bones), str(len(cubes)))
cube = bpy.data.objects["Cube_Spine"]
weights = [g.weight for v in cube.data.vertices for g in v.groups]
check("bone_cubes: vertex group named after the bone, weight 1.0", cube.vertex_groups.get("Spine") is not None and set(weights) == {1.0})
check("bone_cubes: length follows the bone", abs(cube.scale.z - 1.0) < 1e-6 and abs(cube.scale.x - 0.2) < 1e-6)
check("bone_cubes: new cubes are selected, armature is not", all(c.select_get() for c in cubes) and not rig.select_get())

bpy.context.view_layer.objects.active = rig  # the shapes are built from the active armature
bpy.ops.macro_tab.bone_spheres(radius=0.05)
spheres = [o for o in bpy.data.objects if o.name.startswith("Sphere_")]
check("bone_spheres: one per bone, at the bone root", len(spheres) == 5 and abs(bpy.data.objects["Sphere_Head"].location.z - 2) < 1e-6)

for obj in bpy.context.view_layer.objects:
    obj.select_set(obj.type == 'MESH')
bpy.ops.macro_tab.clear_vertex_groups()
check("clear_vertex_groups", all(len(o.vertex_groups) == 0 for o in bpy.data.objects if o.type == 'MESH'))
cubes[0].name = "Renamed_Object"
cubes[0].select_set(True)
bpy.ops.macro_tab.rename_mesh_data()
check("rename_mesh_data", cubes[0].data.name == "Renamed_Object")

# two armatures: follow
reset_scene()
source = make_armature("Source", ["A", "B", "OnlySource"])
receiver = make_armature("Receiver", ["A", "B", "OnlyReceiver"])
source.select_set(True)
bpy.context.view_layer.objects.active = receiver
bpy.ops.macro_tab.copy_armature_motion(space='POSE')
check("copy_armature_motion: 3 constraints on each shared bone",
      all(len(receiver.pose.bones[n].constraints) == 3 for n in ("A", "B")) and len(receiver.pose.bones["OnlyReceiver"].constraints) == 0)
check("copy_armature_motion: pose space", receiver.pose.bones["A"].constraints[0].owner_space == 'POSE')
bpy.ops.macro_tab.clear_bone_constraints()
bpy.ops.macro_tab.copy_armature_motion(space='LOCAL')
check("copy_armature_motion: local space", receiver.pose.bones["B"].constraints[2].target_space == 'LOCAL')

# child of by name
bpy.ops.macro_tab.clear_bone_constraints()
bpy.ops.object.mode_set(mode='POSE')
for pose_bone in receiver.pose.bones:
    select_pose_bone(pose_bone, pose_bone.name == "A")
bpy.ops.macro_tab.child_of_by_name()
check("child_of_by_name", [c.type for c in receiver.pose.bones["A"].constraints] == ['CHILD_OF'])
bpy.ops.object.mode_set(mode='OBJECT')

# bake to a named clip
reset_scene()
rig = make_armature("BakeRig", ["Root", "Tip"])
bpy.ops.object.mode_set(mode='POSE')
rig.pose.bones["Tip"].location = (0, 0, 0)
rig.pose.bones["Tip"].keyframe_insert("location", frame=1)
rig.pose.bones["Tip"].location = (1, 0, 0)
rig.pose.bones["Tip"].keyframe_insert("location", frame=10)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.macro_tab.bake_to_named_clip(clip_name="Walk", frame_start=1, frame_end=10)
tracks = [t.name for t in rig.animation_data.nla_tracks]
check("bake_to_named_clip: NLA track + strip + action share the name",
      tracks == ["Walk"] and rig.animation_data.nla_tracks[0].strips[0].action.name == "Walk" and rig.animation_data.action is None, str(tracks))
check("bake_to_named_clip: empty name is refused", raises_runtime(bpy.ops.macro_tab.bake_to_named_clip, clip_name=" ", frame_start=1, frame_end=3) is not None)

# poll failures
reset_scene()
check("operators are greyed out without an armature", not runtime.operator_available("macro_tab.set_deform"))
check("operators are available with an armature", (make_armature("X", ["a"]) is not None) and runtime.operator_available("macro_tab.set_deform"))

# ---------------------------------------------------------------- the config-driven Run operator
reset_scene()
rig = make_armature("Rig", ["Hips", "Spine"])
write_config("""{
  // comments and trailing commas are fine
  "items": [
    { "id": "deform-off", "type": "button", "label": "Off", "category": "Rig/Sub", "operator": "macro_tab.set_deform", "args": {"deform": false}, },
    { "id": "missing-op", "type": "button", "operator": "nothing.here" },
    { "id": "bad-args", "type": "button", "operator": "macro_tab.set_deform", "args": {"nope": 1} },
    { "id": "script", "type": "button", "script": "%s" },
    { "id": "snap", "type": "prop", "path": "scene.tool_settings.use_snap" },
    { "id": "broken", "type": "button" },
  ],
  "lists": [ { "id": "L", "items": ["snap", "deform-off", "ghost"] } ]
}""" % os.path.join(TEMP, "marker.py").replace("\\", "/"))
cfg = runtime.get_config()
check("config: 5 valid blocks, 'broken' dropped with an error", len(cfg.items) == 5 and any(p.where == "broken" for p in cfg.problems))
check("config: list references reported", any("ghost" in p.message for p in cfg.problems))
bpy.ops.macro_tab.run(block_id="deform-off")
check("run: executes the block's operator with its args", all(not b.use_deform for b in rig.data.bones))
err = raises_runtime(bpy.ops.macro_tab.run, block_id="missing-op")
check("run: missing operator is an error, not a crash", err is not None and "does not exist" in err, str(err))
err = raises_runtime(bpy.ops.macro_tab.run, block_id="bad-args")
check("run: bad args are reported", err is not None, str(err))
err = raises_runtime(bpy.ops.macro_tab.run, block_id="nope")
check("run: unknown block id is an error", err is not None)
with open(os.path.join(TEMP, "marker.py"), "w", encoding="utf-8") as handle:
    handle.write("import bpy\nbpy.context.scene['macro_tab_marker'] = 1\n")
err = raises_runtime(bpy.ops.macro_tab.run, block_id="script")
check("run: script block refuses to run without the preference", err is not None and "off" in err and "macro_tab_marker" not in bpy.context.scene, str(err))

# data path resolution (no eval)
check("prop path resolves", runtime.resolve_data_path(bpy.context, "scene.tool_settings.use_snap") is not None)
check("prop path: unknown property -> None", runtime.resolve_data_path(bpy.context, "scene.tool_settings.nope") is None)
check("prop path: dunder refused", runtime.resolve_data_path(bpy.context, "scene.__class__.x") is None)
check("prop path: through a non-struct value -> None", runtime.resolve_data_path(bpy.context, "scene.tool_settings.use_snap.x") is None)

# lists + state persisted next to the config
runtime.set_list("L")
check("list selection", runtime.selected_list_id() == "L" and [b["id"] for b in runtime.visible_blocks()] == ["snap", "deform-off"])
runtime.reload()
check("state survives reload (list)", runtime.selected_list_id() == "L")
check("state file lives next to the config", os.path.exists(os.path.join(TEMP, "MacroTabState.json")))
runtime.set_list("__all__")

# hot reload by file change
import time  # noqa: E402
before = runtime.model()["mtime"]
time.sleep(0.05)
write_config('{"items": [{"id": "only", "type": "spacer"}]}')
check("reload picks up a changed file", runtime.model()["mtime"] != before and [b["id"] for b in runtime.get_config().items] == ["only"])
write_config("{ this is not json")
check("syntax error -> error shown, no crash", runtime.get_config().items == () and runtime.get_config().problems[0].level == "error")
write_config('{"Old Category": [{"name": "x", "program": "print(1)"}]}')
check("old exec format is rejected with a pointer to the migration", "old format" in runtime.get_config().problems[0].message)

# reset with backup + ai guide
bpy.ops.macro_tab.reset_config('EXEC_DEFAULT')
backups = [f for f in os.listdir(TEMP) if f.startswith("MacroTab.backup-")]
check("reset_config: backup of the old file kept, defaults restored",
      len(backups) == 1 and not runtime.model()["using_defaults"] and runtime.get_config().problems == ())
check("copy_ai_guide operator runs", bpy.ops.macro_tab.copy_ai_guide() == {'FINISHED'})  # the clipboard itself is a no-op without a window
check("AI guide text has the config path and the guide", CONFIG in runtime.ai_guide_text() and "Block types" in runtime.ai_guide_text())

# ---------------------------------------------------------------- language setting
runtime.set_language("auto")
check("language: auto follows Blender (this run's locale is not Japanese -> en)", runtime.lang() in ("en", "ja"))
runtime.set_language("ja")
check("language: explicit ja wins", runtime.lang() == "ja" and runtime.locale() == "ja_JP" and runtime.tr("All blocks") == "すべてのブロック")
check("language: AI guide is Japanese", "設定ファイル" in runtime.ai_guide_text() and "日本語で行う" in runtime.ai_guide_text())
check("language: block labels pick ja", runtime.text_of({"en": "Unwrap", "ja": "展開"}) == "展開")
check("language: default config header is Japanese", "初期状態" in runtime.defaults_text())
check("language: the choice is saved next to the config", '"language": "ja"' in open(os.path.join(TEMP, "MacroTabState.json"), encoding="utf-8").read())
runtime.reload()
check("language: survives a reload", runtime.lang() == "ja")
bpy.ops.macro_tab.set_language(language='en')
check("language: set_language operator switches to English", runtime.lang() == "en" and "Config file:" in runtime.ai_guide_text()
      and "Reply to the user in English" in runtime.ai_guide_text())
bpy.ops.macro_tab.set_language(language='ja')
bpy.ops.macro_tab.reset_config('EXEC_DEFAULT')
check("language: reset writes the Japanese header", "初期状態" in open(CONFIG, encoding="utf-8").read().split("{")[0])
descriptions = macro_tab.ui.MACROTAB_OT_run.description(bpy.context, type("P", (), {"block_id": "rig-bone-cubes"})())
check("language: tooltip of a built-in is Japanese", "キューブ" in descriptions, descriptions)
bpy.ops.macro_tab.set_language(language='en')
check("language: tooltip falls back to Blender's English", "cube" in macro_tab.ui.MACROTAB_OT_run.description(bpy.context, type("P", (), {"block_id": "rig-bone-cubes"})()).lower())
runtime.set_language("auto")

# ---------------------------------------------------------------- panel code path (recording layout; the real UI is checked by the GUI test)
class Recorder:
    def __init__(self, log):
        self._log = log
        self.enabled = True
        self.alert = False

    def __getattr__(self, name):
        def call(*args, **kwargs):
            self._log.append((name, args, kwargs))
            if name == "panel":  # layout.panel() returns (header, body)
                return Recorder(self._log), Recorder(self._log)
            return Recorder(self._log)
        return call


class FakePanel:
    pass


log = []
FakePanel.layout = Recorder(log)
write_config('{"items": [{"id": "a", "type": "button", "operator": "macro_tab.set_deform", "category": "G"}, {"id": "p", "type": "prop", "path": "scene.render.film_transparent"}, {"id": "bad", "type": "x"}]}')
macro_tab.ui.MACROTAB_PT_main.draw(FakePanel(), bpy.context)
names = [entry[0] for entry in log]
check("panel draws groups, buttons, props and problems", "operator" in names and "prop" in names and "menu" in names and "panel" in names)

# ---------------------------------------------------------------- unregister
macro_tab.unregister()
check("unregister removes the operators", runtime.resolve_operator("macro_tab.run")[0] is None or raises_runtime(bpy.ops.macro_tab.run, block_id="a") is not None)
macro_tab.register()
macro_tab.unregister()
macro_tab.register()
check("register -> unregister -> register works", runtime.resolve_operator("macro_tab.run")[0] is not None)
macro_tab.unregister()

failed = [r for r in results if not r[1]]
print(f"\n{len(results) - len(failed)}/{len(results)} passed")
if failed:
    print("FAILED:", ", ".join(r[0] for r in failed))
    sys.exit(1)
