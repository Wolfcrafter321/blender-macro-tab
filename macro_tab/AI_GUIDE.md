# Macro Tab: how to edit the config (guide for AI assistants)

**Reply to the user in English.**

Macro Tab shows buttons and settings in Blender's 3D Viewport sidebar (N panel, tab "Macro Tab").
**What appears is decided only by one JSON file, `MacroTab.json`.** To add or remove a feature, edit that file.
No add-on code change or reinstall is needed: saving the file updates the panel within a second
(or press the reload button in the panel).

- The file path is the first line of the text you were given ("Config file: ...").
  Default: `~/.blender-macro-tab/MacroTab.json`.
- Comments (`//`, `/* */`) and trailing commas are allowed.
- If the panel shows red/blue messages, they are written for you: fix the block they name.
  A broken block is skipped; the other blocks keep working.
- Keep the existing blocks unless the user asks to remove them. Do not rename existing `id`s.

## Shape

```jsonc
{
  "items": [
    // One feature = one block. Add a block to add a feature. Delete the block to remove it.
    { "id": "unwrap", "type": "button", "label": "Unwrap", "category": "UV",
      "operator": "uv.unwrap", "args": { "method": "ANGLE_BASED", "margin": 0.01 } },
    { "id": "snap", "type": "prop", "label": "Snap", "path": "scene.tool_settings.use_snap" }
  ],
  "lists": [
    // Presets: which blocks to show, in this order (chosen from the dropdown at the top).
    { "id": "modeling", "label": "Modeling", "items": ["unwrap", "snap"] }
  ]
}
```

## Keys every block has

| key | meaning |
| --- | --- |
| `id` | required. Unique. Letters, digits, `_`, `-`, `.` |
| `type` | required. `button`, `prop`, `splitter` or `spacer` |
| `label` | text on the button/row. A string, or `{ "en": "Unwrap", "ja": "展開" }` (Blender's UI language decides) |
| `description` | tooltip. Same forms as `label`. A button with no description shows the operator's own description |
| `category` | group name; blocks with the same category share one foldable box. `"Rig/Constraints"` puts a group in a group |
| `enabled` | `false` hides the block without deleting it |

## Block types

### `button`: runs a Blender operator

```jsonc
{ "id": "seam", "type": "button", "label": "Mark Seam", "category": "UV",
  "operator": "mesh.mark_seam", "args": { "clear": false } }
```

- `operator`: the operator's `bl_idname`, `category.name`. Any Blender operator works (`uv.unwrap`, `object.shade_smooth`...),
  plus the ones below that ship with Macro Tab. The Python tooltip of a Blender button shows its idname.
- `args`: keyword arguments, JSON values only (`true`, numbers, text, lists of numbers).
  An enum value is its identifier string, e.g. `"method": "ANGLE_BASED"`.
- `context`: `"EXEC_DEFAULT"` (default) runs it; `"INVOKE_DEFAULT"` opens the operator's dialog first (use for operators that ask for input).
- `icon`: a Blender icon name such as `"TRASH"`.
- `confirm`: a question asked before running (use for destructive blocks).
- The button is greyed out while the operator cannot run in the current context (wrong mode, nothing selected).

Built-in operators that ship with Macro Tab:

| operator | what it does |
| --- | --- |
| `macro_tab.set_deform` | `args: {"deform": true/false}`. Deform on/off for every bone of the active armature |
| `macro_tab.clear_vertex_groups` | delete all vertex groups of the selected meshes |
| `macro_tab.rename_mesh_data` | rename the mesh data of selected meshes to the object name |
| `macro_tab.bone_cubes` / `macro_tab.bone_spheres` | create a cube / sphere per bone, weighted 1.0 to the bone's vertex group |
| `macro_tab.add_copy_transforms` | pose mode: selected bones get Copy Transforms to their `<name> IK` / `<name> FK` partners |
| `macro_tab.copy_armature_motion` | two armatures selected (active = receiver): same-named bones follow the other armature. `args: {"space": "POSE" or "LOCAL"}` |
| `macro_tab.child_of_by_name` | pose mode: Child Of constraints to same-named bones of the other selected armature |
| `macro_tab.clear_bone_constraints` | remove bone constraints. `args: {"selected_only": true}` for selected bones only |
| `macro_tab.toggle_bone_constraints` | mute / unmute bone constraints (selected bones, or all) |
| `macro_tab.bake_to_named_clip` | bake the pose into a named NLA clip. Use `"context": "INVOKE_DEFAULT"` |

### `button` with `script` (off by default)

```jsonc
{ "id": "mine", "type": "button", "label": "My script", "script": "~/blender/my_script.py" }
```

Runs a `.py` file. Disabled unless the user turns on **Allow Script Blocks** in the add-on preferences,
because the file runs with full access to the computer. Prefer `operator` blocks. Never add a `script` block
unless the user asks for it and names the file.

### `prop`: shows a Blender setting inside the panel

```jsonc
{ "id": "transparent", "type": "prop", "label": "Transparent Background", "path": "scene.render.film_transparent" }
```

- `path`: dotted data path starting from the context (`scene`, `object`, `active_object`, `tool_settings`...), ending in the property name.
- Optional: `slider`, `toggle`, `expand` (true/false), `icon`.
- Right-click a setting in Blender > "Copy Data Path" gives `render.film_transparent`; put `scene.` in front.

### `splitter`: a dividing line, optional `label`

```jsonc
{ "id": "sep1", "type": "splitter", "label": "Constraints", "category": "Rig" }
```

### `spacer`: empty space. `size`: `"small"`, `"medium"` (default) or `"large"`

```jsonc
{ "id": "gap1", "type": "spacer", "size": "small" }
```

## Lists

`lists` are presets. Each has `id`, `label` and `items` (block ids in display order). A block can be in several lists.
The dropdown always has "All blocks" first. Unknown ids in `items` show a notice and are skipped.

## Checklist before you finish

1. Every `id` is unique, `type` is one of the four, `button` has exactly one of `operator` / `script`.
2. `operator` really exists (Blender operators: category.name in lowercase).
3. The JSON is valid (comments and trailing commas are fine).
4. Tell the user to press the reload button if the panel did not update by itself.
