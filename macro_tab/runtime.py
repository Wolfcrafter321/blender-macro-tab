"""Loaded config + UI state, hot reload and operator lookup (the Blender-side "model").

Avoids dataclasses / logging / traceback on purpose: some Blender installs ship a Python without linecache.
"""
import os

import bpy

from . import config as config_mod
from . import paths, state as state_mod, translations

ADDON_ID = __package__ or "macro_tab"
DEFAULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "defaults", "MacroTab.json")
PACKAGE_DIR = os.path.dirname(os.path.abspath(__file__))

_model = {
    "loaded": False,
    "config_file": "",
    "mtime": None,
    "using_defaults": False,
    "config": config_mod.empty_config(),
    "state": {"collapsed": {}, "list": None, "language": "auto"},
}
_POLL_SECONDS = 1.0


def preferences():
    try:
        return bpy.context.preferences.addons[ADDON_ID].preferences
    except (KeyError, AttributeError):
        return None


def config_file():
    prefs = preferences()
    return paths.config_path(prefs.config_file if prefs is not None else "")


def _mtime(path):
    try:
        return os.stat(path).st_mtime_ns
    except OSError:
        return None


def reload():
    """(Re)read the config file and the UI state. If the config file does not exist, the defaults stand in."""
    path = config_file()
    mtime = _mtime(path)
    if mtime is not None:
        try:
            cfg = config_mod.parse_text(paths.read_text(path))
        except OSError as exc:
            cfg = config_mod.empty_config([config_mod.Problem("error", "file", f"cannot read {path}: {exc}")])
        using_defaults = False
    else:
        cfg = config_mod.parse_text(paths.read_text(DEFAULTS_FILE))  # the shared body; the header is only comments
        using_defaults = True
    _model.update(loaded=True, config_file=path, mtime=mtime, using_defaults=using_defaults, config=cfg,
                  state=state_mod.load(path))
    return cfg


def model():
    if not _model["loaded"]:
        reload()
    return _model


def get_config():
    return model()["config"]


def block_by_id(block_id):
    for block in get_config().items:
        if block["id"] == block_id:
            return block
    return None


def selected_list_id():
    wanted = model()["state"].get("list")
    if wanted and any(entry["id"] == wanted for entry in get_config().lists):
        return wanted
    return config_mod.ALL_LIST_ID


def visible_blocks():
    return config_mod.select_items(get_config(), selected_list_id())


def language_setting():
    """The user's choice: "auto" (follow Blender), "en" or "ja". Kept in MacroTabState.json."""
    return model()["state"].get("language", "auto")


def lang():
    """The language used for everything Macro Tab shows: "en" or "ja"."""
    setting = language_setting()
    if setting in ("en", "ja"):
        return setting
    try:
        blender = bpy.app.translations.locale or ""
    except AttributeError:
        blender = ""
    return "ja" if blender.startswith("ja") else "en"


def locale():
    return "ja_JP" if lang() == "ja" else "en_US"


def tr(text):
    """Translate a Macro Tab UI string (draw it with translate=False so Blender does not translate it again)."""
    return translations.tr(text, lang())


def set_language(value):
    if value in state_mod.LANGUAGES:
        model()["state"]["language"] = value
        _save_state()


def text_of(value, fallback=""):
    return config_mod.resolve_text(value, locale(), fallback)


def _save_state():
    m = model()
    state_mod.save(m["config_file"], m["state"])


def set_list(list_id):
    model()["state"]["list"] = None if list_id == config_mod.ALL_LIST_ID else list_id
    _save_state()


def ai_guide_text():
    """What "Copy Guide for AI" puts on the clipboard (in the chosen language)."""
    return paths.ai_guide_text(PACKAGE_DIR, lang(), config_file())


def defaults_text():
    """Default config with its header comment in the chosen language."""
    return paths.defaults_text(PACKAGE_DIR, lang())


def ensure_config_file():
    """Create the user config from the defaults if it is missing. Returns its path."""
    path = config_file()
    if not os.path.exists(path):
        paths.write_text_atomic(path, defaults_text())
        reload()
    return path


def resolve_operator(idname):
    """Return (callable, rna_type) for a bpy.ops idname, or (None, None) if there is no such operator."""
    category, _, name = idname.partition(".")
    try:
        func = getattr(getattr(bpy.ops, category), name)
        return func, func.get_rna_type()
    except (AttributeError, KeyError, RuntimeError, ValueError):
        return None, None


def operator_available(idname):
    """Can this operator run right now (exists + its poll passes)? Unknown poll errors count as available."""
    func, _ = resolve_operator(idname)
    if func is None:
        return False
    try:
        return bool(func.poll())
    except RuntimeError:
        return True


def resolve_data_path(context, path):
    """Resolve "scene.render.film_transparent" to (owner, property name) without eval. None if impossible."""
    parts = path.split(".")
    owner = context
    for part in parts[:-1]:
        if part.startswith("_"):
            return None
        try:
            owner = getattr(owner, part)
        except AttributeError:
            return None
        if owner is None:
            return None
    prop = parts[-1]
    try:
        if prop in owner.bl_rna.properties:
            return owner, prop
    except AttributeError:
        pass
    return None


def tag_redraw():
    wm = bpy.context.window_manager
    if wm is None:
        return
    for window in wm.windows:
        for area in window.screen.areas:
            area.tag_redraw()


def _poll_timer():
    prefs = preferences()
    if prefs is None or prefs.auto_reload:
        m = model()
        if _mtime(m["config_file"]) != m["mtime"] or config_file() != m["config_file"]:
            reload()
            tag_redraw()
    return _POLL_SECONDS


def start_watching():
    if not bpy.app.timers.is_registered(_poll_timer):
        bpy.app.timers.register(_poll_timer, first_interval=_POLL_SECONDS, persistent=True)


def stop_watching():
    if bpy.app.timers.is_registered(_poll_timer):
        bpy.app.timers.unregister(_poll_timer)


def forget():
    _model.update(loaded=False)
