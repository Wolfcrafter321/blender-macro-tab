"""Opens the real Blender UI, shows the Macro Tab panel and saves screenshots, then quits.

    set BLENDER_USER_RESOURCES=<empty temp folder>      (isolated profile, with the extension installed + enabled)
    set MACRO_TAB_CONFIG=<temp folder>\\MacroTab.json    (so the real ~/.blender-macro-tab is never touched)
    set MACRO_TAB_SHOTS=<folder for the screenshots>
    blender --no-window-focus --enable-event-simulate --python tests/blender/gui_check.py

Result: <shots>/en.png, folded.png, ja.png and gui_result.txt (OK or the problems found).
Needs a display, so it is run by hand / by the tools\\run_tests.ps1 -Gui switch, not in CI.
"""
import os
import sys

import bpy

SHOTS = os.environ.get("MACRO_TAB_SHOTS", os.path.join(os.path.dirname(os.path.abspath(__file__)), "shots"))
os.makedirs(SHOTS, exist_ok=True)
problems = []
step = {"n": 0}
tabs = {"next": 150}

SAMPLE = """{
  "items": [
    { "id": "unwrap", "type": "button", "label": {"en": "Unwrap", "ja": "展開"}, "category": "UV", "operator": "uv.unwrap", "args": {"margin": 0.01} },
    { "id": "seam", "type": "button", "label": "Mark Seam", "category": "UV", "operator": "mesh.mark_seam" },
    { "id": "deform", "type": "button", "label": "Deform OFF", "category": "Rig/Bones", "operator": "macro_tab.set_deform", "args": {"deform": false}, "icon": "BONE_DATA" },
    { "id": "sep", "type": "splitter", "label": "Settings" },
    { "id": "snap", "type": "prop", "label": "Snap", "path": "scene.tool_settings.use_snap" },
    { "id": "gap", "type": "spacer", "size": "large" },
    { "id": "myscript", "type": "button", "label": "Run my script", "script": "__MARKER__" },
    { "id": "ghost", "type": "button", "operator": "nothing.here", "label": "Missing operator" },
    { "id": "bad", "type": "button" }
  ],
  "lists": [ { "id": "small", "label": {"en": "Small", "ja": "小さい"}, "items": ["snap", "unwrap"] } ]
}
"""


def note(text):
    print("GUI:", text)


def sidebar_area():
    for window in bpy.context.window_manager.windows:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                return window, area
    return None, None


def screenshot(name):
    window, area = sidebar_area()
    path = os.path.join(SHOTS, name)
    with bpy.context.temp_override(window=window, area=area):
        bpy.ops.screen.screenshot_area(filepath=path)
    note(f"saved {path}")


def tick():
    try:
        return _tick()
    except Exception as exc:  # an exception would stop the timer and leave Blender open
        problems.append(f"{type(exc).__name__}: {exc}")
        return finish()


def _tick():
    n = step["n"]
    step["n"] += 1
    window, area = sidebar_area()
    if n == 0:
        enabled = [name for name in bpy.context.preferences.addons.keys() if name.endswith("macro_tab")]
        if not enabled:
            problems.append("extension is not enabled in this profile")
            return finish()
        marker = os.path.join(SHOTS, "marker_script.py").replace("\\", "/")
        with open(marker, "w", encoding="utf-8") as handle:
            handle.write("import bpy\nbpy.context.scene['macro_tab_marker'] = 1\n")
        os.makedirs(os.path.dirname(os.environ["MACRO_TAB_CONFIG"]), exist_ok=True)
        with open(os.environ["MACRO_TAB_CONFIG"], "w", encoding="utf-8") as handle:
            handle.write(SAMPLE.replace("__MARKER__", marker))
        view = bpy.context.preferences.view
        view.language = 'en_US'
        view.use_translate_interface = True
        area.spaces.active.show_region_ui = True
        window.event_simulate(type='ESC', value='PRESS')  # close the splash screen
        window.event_simulate(type='ESC', value='RELEASE')
        area.tag_redraw()
        return 1.0
    if n == 1:
        # click sidebar tabs (the stack on the right edge) until "Macro Tab" is the active one
        region = [r for r in area.regions if r.type == 'UI'][0]
        if region.active_panel_category == "Macro Tab":
            area.tag_redraw()
            return 1.0
        offset = tabs["next"]
        tabs["next"] += 18
        if offset > 520:
            problems.append("could not find the Macro Tab tab by clicking")
            return finish()
        x = region.x + region.width - 6
        y = region.y + region.height - offset
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
        window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
        step["n"] = 1  # check again on the next tick
        return 0.4
    if n == 2:
        if area.regions and [r for r in area.regions if r.type == 'UI'][0].active_panel_category != "Macro Tab":
            problems.append("Macro Tab is not the active sidebar tab")
        screenshot("en.png")
        import importlib
        runtime = importlib.import_module(enabled_name() + ".runtime")
        cfg = runtime.get_config()
        if len(cfg.items) != 8:
            problems.append(f"expected 8 blocks from the sample, got {len(cfg.items)}: {[i['id'] for i in cfg.items]}")
        if not any("bad" == p.where for p in cfg.problems):
            problems.append("the broken block 'bad' was not reported")
        # hover the "UV" group header first (the next tick presses on it)
        x, top = 1329, window.height - 197
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=top)
        area.tag_redraw()
        return 0.5
    if n == 3:
        # drag from the arrow of "UV" down over "Rig" (a smoke test only: Blender ignores simulated events on panel
        # headers, so folded.png is not asserted; check drag-folding by hand)
        x, top = 1329, window.height - 197
        window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=top)
        for dy in range(2, 140, 6):
            window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=top - dy)
        window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=top - 140)
        area.tag_redraw()
        return 1.5
    if n == 4:
        if not step.get("dialog"):
            screenshot("folded.png")
            with bpy.context.temp_override(window=window, area=area):
                bpy.ops.macro_tab.set_list(list_id="small")
        import importlib
        runtime = importlib.import_module(enabled_name() + ".runtime")
        prefs = runtime.preferences()
        if prefs is None:
            problems.append("add-on preferences are not reachable (bl_idname mismatch?)")
        else:
            if not step.get("dialog"):
                # scripts are off: pressing the button opens a dialog (not an error) and runs nothing
                step["dialog"] = True
                with bpy.context.temp_override(window=window, area=area):
                    bpy.ops.macro_tab.run('INVOKE_DEFAULT', block_id="myscript")
                area.tag_redraw()
                step["n"] = 4  # come back to this step after the dialog is on screen
                return 1.0
            screenshot("script_dialog.png")
            window.event_simulate(type='ESC', value='PRESS')   # cancel the dialog
            window.event_simulate(type='ESC', value='RELEASE')
            if bpy.context.scene.get("macro_tab_marker") == 1 or prefs.allow_scripts:
                problems.append("script ran or was allowed before the user pressed Allow and Run")
            try:
                bpy.ops.macro_tab.run(block_id="myscript")
                problems.append("script block ran although Allow Script Blocks is off")
            except RuntimeError:
                pass
            # "Allow and Run" in the dialog = execute with allow_now: turns the preference on, then runs
            with bpy.context.temp_override(window=window, area=area):
                bpy.ops.macro_tab.run('EXEC_DEFAULT', block_id="myscript", allow_now=True)
            if bpy.context.scene.get("macro_tab_marker") != 1 or not prefs.allow_scripts:
                problems.append("Allow and Run did not allow and run the script")
            prefs.allow_scripts = False
        with bpy.context.temp_override(window=window, area=area):
            bpy.ops.macro_tab.set_list(list_id="__all__")
        # Blender stays in English; Macro Tab's own language setting switches the panel to Japanese
        with bpy.context.temp_override(window=window, area=area):
            bpy.ops.macro_tab.set_language(language='ja')
        area.tag_redraw()
        return 1.5
    if n == 5:
        screenshot("ja.png")
        return finish()
    return None


def enabled_name():
    return [name for name in bpy.context.preferences.addons.keys() if name.endswith("macro_tab")][0]


def finish():
    with open(os.path.join(SHOTS, "gui_result.txt"), "w", encoding="utf-8") as handle:
        handle.write("OK\n" if not problems else "\n".join(problems) + "\n")
    note("result: " + ("OK" if not problems else "; ".join(problems)))
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=3.0)
