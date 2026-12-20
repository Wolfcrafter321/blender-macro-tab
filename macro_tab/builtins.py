"""bl_idnames of the operators shipped in macro_tab/actions (pure list so that tests without Blender
can check the defaults; tests/blender/run_blender_tests.py verifies it matches the real classes)."""

BUILTIN_IDNAMES = (
    "macro_tab.add_copy_transforms",
    "macro_tab.copy_armature_motion",
    "macro_tab.child_of_by_name",
    "macro_tab.clear_bone_constraints",
    "macro_tab.bone_cubes",
    "macro_tab.bone_spheres",
    "macro_tab.set_deform",
    "macro_tab.toggle_bone_constraints",
    "macro_tab.bake_to_named_clip",
    "macro_tab.rename_mesh_data",
    "macro_tab.clear_vertex_groups",
)
