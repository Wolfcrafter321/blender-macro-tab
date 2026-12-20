"""Panel, menus, preferences and the operators that run blocks. The only module that draws UI."""
import os
import datetime

import bpy

from . import runtime
from . import config as config_mod
from . import paths, state as state_mod, translations


def _tr(text):
    """Macro Tab's own language setting (not Blender's). Draw the result with translate=False."""
    return runtime.tr(text)


# ---------------------------------------------------------------- operators

class MACROTAB_OT_run(bpy.types.Operator):
    """Run one button block of MacroTab.json (its operator or script)"""
    bl_idname = "macro_tab.run"
    bl_label = "Run Block"
    bl_options = {'UNDO'}

    block_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    # set only by the "scripts are off" dialog when the user presses its "Allow and Run" button
    allow_now: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        block = runtime.block_by_id(properties.block_id)
        if block is None:
            return ""
        text = runtime.text_of(block.get("description"))
        if text:
            return text
        if "operator" in block:
            translated = translations.description(block["operator"], runtime.lang())
            if translated:
                return translated
            _, rna = runtime.resolve_operator(block["operator"])
            if rna is not None:
                return rna.description
        return ""

    def _scripts_blocked(self, block):
        if block is None or "script" not in block:
            return False
        prefs = runtime.preferences()
        return prefs is None or not prefs.allow_scripts

    def invoke(self, context, event):
        block = runtime.block_by_id(self.block_id)
        if self._scripts_blocked(block) and runtime.preferences() is not None:
            # a dialog instead of an error: say why nothing ran, and let the user decide
            self.allow_now = True  # execute() only runs if the user presses "Allow and Run"
            title = _tr("Script blocks are off")
            confirm = _tr("Allow and Run")
            try:
                return context.window_manager.invoke_props_dialog(self, width=420, title=title, confirm_text=confirm)
            except TypeError:
                return context.window_manager.invoke_props_dialog(self, width=420)
        if block is not None and block.get("confirm"):
            message = runtime.text_of(block["confirm"])
            try:
                return context.window_manager.invoke_confirm(self, event, title=runtime.text_of(block.get("label"), "Macro Tab"), message=message)
            except TypeError:
                return context.window_manager.invoke_confirm(self, event)
        return self.execute(context)

    def draw(self, context):
        block = runtime.block_by_id(self.block_id)
        col = self.layout.column()
        col.label(text=_tr("This button runs a Python script file:"), icon='ERROR', translate=False)
        col.label(text=paths.expand(block["script"]) if block else "", translate=False)
        col.separator()
        for line in _tr("A script can do anything on this computer. Run it only if you trust it.").split("\n"):
            col.label(text=line, translate=False)
        col.label(text=_tr("Allow and Run turns on 'Allow Script Blocks' in the add-on preferences."), translate=False)

    def execute(self, context):
        if self.allow_now:
            prefs = runtime.preferences()
            if prefs is not None:
                prefs.allow_scripts = True
        block = runtime.block_by_id(self.block_id)
        if block is None or block["type"] != "button":
            self.report({'ERROR'}, f"Block '{self.block_id}' was not found (reload the config?)")
            return {'CANCELLED'}
        label = runtime.text_of(block.get("label"), block["id"])
        if "operator" in block:
            func, _ = runtime.resolve_operator(block["operator"])
            if func is None:
                self.report({'ERROR'}, f"{label}: operator '{block['operator']}' does not exist in this Blender")
                return {'CANCELLED'}
            try:
                result = func(block["context"], **block["args"])
            except Exception as exc:  # operators raise RuntimeError for failed polls, TypeError for bad args...
                self.report({'ERROR'}, f"{label}: {exc}")
                return {'CANCELLED'}
            return {'CANCELLED'} if result == {'CANCELLED'} else {'FINISHED'}
        return self._run_script(block, label)

    def _run_script(self, block, label):
        prefs = runtime.preferences()
        if prefs is None or not prefs.allow_scripts:
            self.report({'ERROR'}, f"{label}: script blocks are off. Turn on 'Allow Script Blocks' in the add-on preferences")
            return {'CANCELLED'}
        path = paths.expand(block["script"])
        if not os.path.isfile(path):
            self.report({'ERROR'}, f"{label}: script not found: {path}")
            return {'CANCELLED'}
        import runpy
        try:
            runpy.run_path(path, run_name="__main__")
        except Exception as exc:
            self.report({'ERROR'}, f"{label}: {type(exc).__name__}: {exc}")
            return {'CANCELLED'}
        return {'FINISHED'}


class MACROTAB_OT_reload(bpy.types.Operator):
    bl_idname = "macro_tab.reload"
    bl_label = "Reload Config"
    bl_description = "Read MacroTab.json again (it is also reloaded automatically when the file is saved)"

    def execute(self, context):
        cfg = runtime.reload()
        runtime.tag_redraw()
        self.report({'INFO'}, f"Loaded {config_mod.count_features(cfg.items)} blocks")
        return {'FINISHED'}


class MACROTAB_OT_open_config(bpy.types.Operator):
    bl_idname = "macro_tab.open_config"
    bl_label = "Open Config File"
    bl_description = "Open MacroTab.json in your editor (it is created from the defaults first if it does not exist)"

    def execute(self, context):
        path = runtime.ensure_config_file()
        bpy.ops.wm.path_open(filepath=path)
        return {'FINISHED'}


class MACROTAB_OT_reset_config(bpy.types.Operator):
    bl_idname = "macro_tab.reset_config"
    bl_label = "Reset Config to Defaults"
    bl_description = "Replace MacroTab.json with the default one. The current file is kept as MacroTab.backup-<date>.json"

    def invoke(self, context, event):
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        path = runtime.config_file()
        defaults = runtime.defaults_text()
        try:
            backup = state_mod.reset_config(path, defaults, datetime.datetime.now())
        except OSError as exc:
            self.report({'ERROR'}, f"Could not write {path}: {exc}")
            return {'CANCELLED'}
        runtime.reload()
        runtime.tag_redraw()
        self.report({'INFO'}, "Reset" + (f" (backup: {os.path.basename(backup)})" if backup else ""))
        return {'FINISHED'}


class MACROTAB_OT_open_backup_folder(bpy.types.Operator):
    bl_idname = "macro_tab.open_backup_folder"
    bl_label = "Open Config Folder"
    bl_description = "Open the folder that holds MacroTab.json and its backups"

    def execute(self, context):
        folder = os.path.dirname(runtime.config_file())
        os.makedirs(folder, exist_ok=True)
        bpy.ops.wm.path_open(filepath=folder)
        return {'FINISHED'}


class MACROTAB_OT_copy_ai_guide(bpy.types.Operator):
    bl_idname = "macro_tab.copy_ai_guide"
    bl_label = "Copy Guide for AI"
    bl_description = "Copy the config location and how to write blocks to the clipboard, to paste into your AI assistant"

    def execute(self, context):
        context.window_manager.clipboard = runtime.ai_guide_text()
        self.report({'INFO'}, "Copied. Paste it into your AI together with what you want to add or remove")
        return {'FINISHED'}


class MACROTAB_OT_set_language(bpy.types.Operator):
    bl_idname = "macro_tab.set_language"
    bl_label = "Set Language"
    bl_description = "Language of Macro Tab's panel, block labels and the guide copied for AI (Auto follows Blender)"

    language: bpy.props.EnumProperty(
        name="Language",
        items=[('auto', "Auto (follow Blender)", ""), ('en', "English", ""), ('ja', "Japanese", "")],
        default='auto',
        options={'HIDDEN', 'SKIP_SAVE'},
    )

    def execute(self, context):
        runtime.set_language(self.language)
        runtime.tag_redraw()
        return {'FINISHED'}


def draw_language_choices(layout):
    current = runtime.language_setting()
    for value, text in (('auto', "Auto (follow Blender)"), ('en', "English"), ('ja', "日本語")):
        op = layout.operator("macro_tab.set_language", text=text, translate=False,
                             icon='CHECKMARK' if current == value else 'BLANK1')
        op.language = value


class MACROTAB_OT_set_list(bpy.types.Operator):
    bl_idname = "macro_tab.set_list"
    bl_label = "Show List"
    bl_description = "Choose which blocks are shown"

    list_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def execute(self, context):
        runtime.set_list(self.list_id)
        runtime.tag_redraw()
        return {'FINISHED'}


# ---------------------------------------------------------------- menus

class MACROTAB_MT_lists(bpy.types.Menu):
    bl_idname = "MACROTAB_MT_lists"
    bl_label = "Lists"

    def draw(self, context):
        layout = self.layout
        current = runtime.selected_list_id()
        op = layout.operator("macro_tab.set_list", text=_tr("All blocks"), translate=False,
                             icon='CHECKMARK' if current == config_mod.ALL_LIST_ID else 'BLANK1')
        op.list_id = config_mod.ALL_LIST_ID
        for entry in runtime.get_config().lists:
            op = layout.operator("macro_tab.set_list", text=runtime.text_of(entry["label"], entry["id"]), translate=False,
                                 icon='CHECKMARK' if current == entry["id"] else 'BLANK1')
            op.list_id = entry["id"]


class MACROTAB_MT_language(bpy.types.Menu):
    bl_idname = "MACROTAB_MT_language"
    bl_label = "Language"

    def draw(self, context):
        draw_language_choices(self.layout)


class MACROTAB_MT_more(bpy.types.Menu):
    bl_idname = "MACROTAB_MT_more"
    bl_label = "Macro Tab"

    def draw(self, context):
        layout = self.layout
        layout.operator("macro_tab.open_config", text=_tr("Open Config File"), translate=False, icon='TEXT')
        layout.operator("macro_tab.open_backup_folder", text=_tr("Open Config Folder"), translate=False, icon='FILE_FOLDER')
        layout.operator("macro_tab.copy_ai_guide", text=_tr("Copy Guide for AI"), translate=False, icon='COPYDOWN')
        layout.separator()
        layout.menu("MACROTAB_MT_language", text=_tr("Language"), translate=False, icon='WORLD')
        layout.separator()
        layout.operator("macro_tab.reset_config", text=_tr("Reset Config to Defaults"), translate=False, icon='LOOP_BACK')


# ---------------------------------------------------------------- preferences

class MACROTAB_AP_preferences(bpy.types.AddonPreferences):
    bl_idname = runtime.ADDON_ID

    config_file: bpy.props.StringProperty(
        name="Config File",
        description="Path of MacroTab.json. Empty = ~/.blender-macro-tab/MacroTab.json (or $MACRO_TAB_CONFIG if set)",
        subtype='FILE_PATH',
        default="",
    )
    auto_reload: bpy.props.BoolProperty(
        name="Reload When Saved",
        description="Re-read MacroTab.json automatically when the file changes",
        default=True,
    )
    allow_scripts: bpy.props.BoolProperty(
        name="Allow Script Blocks",
        description='Let "script" blocks run .py files from your config. Those files run with full access to your computer: '
                    "turn this on only for config files you wrote or trust",
        default=False,
    )

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "config_file", text=_tr("Config File"), translate=False)
        layout.label(text=f"{_tr('In use')}: {runtime.config_file()}", icon='FILE', translate=False)
        layout.prop(self, "auto_reload", text=_tr("Reload When Saved"), translate=False)
        box = layout.box()
        box.label(text=_tr("Language"), icon='WORLD', translate=False)
        row = box.row(align=True)
        current = runtime.language_setting()
        for value, text in (('auto', _tr("Auto (follow Blender)")), ('en', "English"), ('ja', "日本語")):
            op = row.operator("macro_tab.set_language", text=text, translate=False, icon='CHECKMARK' if current == value else 'NONE')
            op.language = value
        box = layout.box()
        box.prop(self, "allow_scripts", text=_tr("Allow Script Blocks"), translate=False)
        if self.allow_scripts:
            box.label(text=_tr("Script blocks can run any Python file named in your config."), icon='ERROR', translate=False)
        row = layout.row()
        row.operator("macro_tab.open_config", text=_tr("Open Config File"), translate=False, icon='TEXT')
        row.operator("macro_tab.open_backup_folder", text=_tr("Open Config Folder"), translate=False, icon='FILE_FOLDER')
        row.operator("macro_tab.reset_config", text=_tr("Reset Config to Defaults"), translate=False, icon='LOOP_BACK')


# ---------------------------------------------------------------- panel

_SPACER = {"small": 0.5, "medium": 1.0, "large": 2.0}


def _wrap(text, width=30):
    """Split a long message into lines that fit a narrow sidebar."""
    lines = []
    for paragraph in text.split("\n"):
        line = ""
        for word in paragraph.split(" "):
            if line and len(line) + 1 + len(word) > width:
                lines.append(line)
                line = word
            else:
                line = word if not line else line + " " + word
        lines.append(line)
    return lines


def _draw_problems(layout, problems):
    shown = problems[:6]
    box = layout.box()
    box.alert = any(p.level == "error" for p in shown)
    for problem in shown:
        icon = 'ERROR' if problem.level == "error" else 'INFO'
        lines = _wrap(f"{problem.where}: {problem.message}")
        col = box.column(align=True)
        col.label(text=lines[0], icon=icon, translate=False)
        for line in lines[1:]:
            col.label(text=line, icon='BLANK1', translate=False)
    if len(problems) > len(shown):
        box.label(text=f"... +{len(problems) - len(shown)}", translate=False)


def _draw_block(context, layout, block):
    kind = block["type"]
    if kind == "splitter":
        try:
            layout.separator(type='LINE')
        except TypeError:
            layout.separator()
        label = runtime.text_of(block.get("label"))
        if label:
            layout.label(text=label, translate=False)
        return
    if kind == "spacer":
        layout.separator(factor=_SPACER[block["size"]])
        return
    label = runtime.text_of(block.get("label"))
    if kind == "button":
        text = label or block.get("operator", block["id"])
        available = True
        if "operator" in block:
            func, _ = runtime.resolve_operator(block["operator"])
            if func is None:
                layout.label(text=f"{text} ({_tr('unavailable')})", icon='ERROR', translate=False)
                return
            available = runtime.operator_available(block["operator"])
        row = layout.row()
        row.enabled = available
        op = row.operator("macro_tab.run", text=text, icon=block.get("icon", 'NONE'), translate=False)
        op.block_id = block["id"]
        return
    if kind == "prop":
        target = runtime.resolve_data_path(context, block["path"])
        if target is None:
            layout.label(text=f"{label or block['path']} ({_tr('unavailable')})", icon='ERROR', translate=False)
            return
        owner, name = target
        options = {}
        for key in ("slider", "toggle", "expand"):
            if key in block:
                options[key] = block[key]
        if "icon" in block:
            options["icon"] = block["icon"]
        layout.prop(owner, name, text=label, translate=False, **options)


def _draw_entries(context, layout, entries):
    for entry in entries:
        if isinstance(entry, config_mod.Group):
            # A real Blender layout panel: click the arrow to fold, or drag over several arrows to fold/unfold them
            # all until the mouse is released (the same as Blender's own panels).
            header, body = layout.panel("macrotab_group_" + entry.path, default_closed=False)
            header.label(text=entry.name, translate=False)
            if body is not None:
                _draw_entries(context, body.column(), entry.children)
        else:
            _draw_block(context, layout, entry)


class MACROTAB_PT_main(bpy.types.Panel):
    bl_idname = "MACROTAB_PT_main"
    bl_label = "Macro Tab"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Macro Tab"

    def draw(self, context):
        layout = self.layout
        model = runtime.model()
        cfg = model["config"]

        row = layout.row(align=True)
        current = runtime.selected_list_id()
        title = _tr("All blocks")
        for entry in cfg.lists:
            if entry["id"] == current:
                title = runtime.text_of(entry["label"], entry["id"])
        row.menu("MACROTAB_MT_lists", text=title, icon='PRESET', translate=False)
        row.operator("macro_tab.reload", text="", icon='FILE_REFRESH')
        row.menu("MACROTAB_MT_more", text="", icon='DOWNARROW_HLT')

        if model["using_defaults"]:
            box = layout.box()
            box.label(text=_tr("Showing the default blocks."), icon='INFO', translate=False)
            box.operator("macro_tab.open_config", text=_tr("Create my config"), icon='TEXT', translate=False)
        if cfg.problems:
            _draw_problems(layout, list(cfg.problems))

        blocks = runtime.visible_blocks()
        if not blocks and not cfg.problems:
            layout.label(text=_tr("Nothing to show."), translate=False)
        _draw_entries(context, layout, config_mod.build_tree(blocks))


CLASSES = (
    MACROTAB_OT_run,
    MACROTAB_OT_reload,
    MACROTAB_OT_open_config,
    MACROTAB_OT_reset_config,
    MACROTAB_OT_open_backup_folder,
    MACROTAB_OT_copy_ai_guide,
    MACROTAB_OT_set_language,
    MACROTAB_OT_set_list,
    MACROTAB_MT_lists,
    MACROTAB_MT_language,
    MACROTAB_MT_more,
    MACROTAB_AP_preferences,
    MACROTAB_PT_main,
)
