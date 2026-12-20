"""Macro Tab: a side-panel of one-click macros, configured from an external MacroTab.json.

This package is a Blender add-on / extension. bpy is only imported inside register() so that the
pure modules (config, kinds, jsonc, legacy, paths, state) can be tested with a normal Python.
"""

bl_info = {
    "name": "Macro Tab",
    "author": "Wolfcrafter321",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "3D Viewport > Sidebar (N) > Macro Tab",
    "description": "One-click macros in the sidebar. Add or remove them as blocks in MacroTab.json",
    "category": "Interface",
    "doc_url": "https://github.com/Wolfcrafter321/blender-macro-tab",
    "support": "COMMUNITY",
}

_registered_classes = ()


def register():
    global _registered_classes
    import bpy
    from . import actions, runtime, translations, ui

    classes = (*actions.CLASSES, *ui.CLASSES)
    for cls in classes:
        bpy.utils.register_class(cls)
    _registered_classes = classes
    try:
        bpy.app.translations.register(runtime.ADDON_ID, translations.build())
    except ValueError:
        pass  # already registered by an earlier, failed unregister
    runtime.forget()
    runtime.start_watching()


def unregister():
    global _registered_classes
    import bpy
    from . import runtime

    runtime.stop_watching()
    try:
        bpy.app.translations.unregister(runtime.ADDON_ID)
    except (ValueError, KeyError):
        pass
    for cls in reversed(_registered_classes):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
    _registered_classes = ()
