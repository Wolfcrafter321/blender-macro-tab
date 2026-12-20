"""Convert the pre-1.0 MacroTab.json ("program" strings that were exec'd) to the block format.

Only calls we recognise are converted: the old built-in helper functions and plain
bpy.ops.<category>.<name>(literal arguments). Anything else is reported, never executed.
Pure Python (uses ast, no bpy).
"""
import ast
import re

# old "module.function" -> (new operator, args, context)
KNOWN_CALLS = {
    "RigUtil.rig_util.clear_all_vertex_groups": ("macro_tab.clear_vertex_groups", {}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.clear_all_constraints_from_joints": ("macro_tab.clear_bone_constraints", {}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.add_copy_transform_const": ("macro_tab.add_copy_transforms", {}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.add_copy_trs_const": ("macro_tab.copy_armature_motion", {"space": "LOCAL"}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.add_childof_const_by_same_name": ("macro_tab.child_of_by_name", {}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.create_bone_cubes": ("macro_tab.bone_cubes", {}, "EXEC_DEFAULT"),
    "RigUtil.rig_util.create_bone_spheres": ("macro_tab.bone_spheres", {}, "EXEC_DEFAULT"),
    "AnimUtil.anim_util.toggle_selected_bones_constraints": ("macro_tab.toggle_bone_constraints", {}, "EXEC_DEFAULT"),
    "AnimUtil.anim_util.clear_all_constraints": ("macro_tab.clear_bone_constraints", {}, "EXEC_DEFAULT"),
    "AnimUtil.anim_util.armature_to_armature_const_all": ("macro_tab.copy_armature_motion", {"space": "POSE"}, "EXEC_DEFAULT"),
    "AnimUtil.anim_util.bake_animation_to_named_clip": ("macro_tab.bake_to_named_clip", {}, "INVOKE_DEFAULT"),
    "Common.common.rename_mesh_data_to_object_name": ("macro_tab.rename_mesh_data", {}, "EXEC_DEFAULT"),
}
# functions that took an argument: dotted name -> (operator, argument name)
KNOWN_CALLS_WITH_BOOL = {
    "testing.SetNotToDeform.run": ("macro_tab.set_deform", "deform"),
}
DROPPED = {"testing.geomgen.run": "test helper that deletes every object (not carried over)"}


def _dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def convert_program(program):
    """Returns (operator, args, context, note). operator is None when it cannot be converted."""
    try:
        tree = ast.parse(program.strip())
    except SyntaxError:
        return None, {}, "EXEC_DEFAULT", "not valid Python"
    calls = [n.value for n in tree.body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call)]
    if len(calls) != 1:
        return None, {}, "EXEC_DEFAULT", "does not consist of exactly one call"
    call = calls[0]
    name = _dotted(call.func)
    if name is None:
        return None, {}, "EXEC_DEFAULT", "unrecognised call"
    if name in DROPPED:
        return None, {}, "EXEC_DEFAULT", DROPPED[name]
    if name in KNOWN_CALLS:
        operator, args, context = KNOWN_CALLS[name]
        return operator, dict(args), context, ""
    if name in KNOWN_CALLS_WITH_BOOL:
        operator, arg_name = KNOWN_CALLS_WITH_BOOL[name]
        try:
            value = ast.literal_eval(call.args[0]) if call.args else True
        except ValueError:
            return None, {}, "EXEC_DEFAULT", "argument is not a literal"
        return operator, {arg_name: bool(value)}, "EXEC_DEFAULT", ""
    if name.startswith("bpy.ops.") and name.count(".") == 3:
        _, _, category, op_name = name.split(".")
        args = {}
        for keyword in call.keywords:
            try:
                args[keyword.arg] = ast.literal_eval(keyword.value)
            except ValueError:
                return None, {}, "EXEC_DEFAULT", f"argument {keyword.arg} is not a literal"
        if call.args:
            return None, {}, "EXEC_DEFAULT", "positional arguments are not supported"
        return f"{category}.{op_name}", args, "EXEC_DEFAULT", ""
    return None, {}, "EXEC_DEFAULT", f"{name}() is not a known helper (arbitrary code is no longer run from the config)"


def _slug(text):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return slug or "block"


def convert(data):
    """Convert old-format data (dict) to ({"items": [...]}, notes). notes: list of strings."""
    items = []
    notes = []
    used = set()

    def unique(base):
        candidate = base
        number = 2
        while candidate in used:
            candidate = f"{base}-{number}"
            number += 1
        used.add(candidate)
        return candidate

    def add_buttons(buttons, category):
        for button in buttons:
            name = button.get("name", "button")
            operator, args, context, note = convert_program(button.get("program", ""))
            if operator is None:
                notes.append(f'skipped "{category}/{name}": {note}')
                continue
            block = {"id": unique(_slug(f"{category}-{name}")), "type": "button", "label": name, "category": category,
                     "operator": operator}
            description = button.get("description", "")
            if description and description != "Test":
                block["description"] = description
            if args:
                block["args"] = args
            if context != "EXEC_DEFAULT":
                block["context"] = context
            items.append(block)

    def walk(content, path):
        if isinstance(content, list):
            add_buttons(content, path)
            return
        add_buttons(content.get("buttons", []), path)
        for child_name, child in content.get("children", {}).items():
            walk(child, f"{path}/{child_name}")

    for category, content in data.items():
        walk(content, category)
    return {"items": items}, notes
