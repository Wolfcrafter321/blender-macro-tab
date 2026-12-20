"""UI state that should survive a restart: collapsed groups and the selected list.
Stored in MacroTabState.json next to the config. Pure Python."""
import json
import os

from . import paths


LANGUAGES = ("auto", "en", "ja")
DEFAULT_STATE = {"collapsed": {}, "list": None, "language": "auto"}


def load(config_file):
    path = paths.state_path(config_file)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return dict(DEFAULT_STATE, collapsed={})
    if not isinstance(data, dict):
        return dict(DEFAULT_STATE, collapsed={})
    collapsed = data.get("collapsed", {})
    if not isinstance(collapsed, dict):
        collapsed = {}
    selected = data.get("list")
    language = data.get("language")
    return {
        "collapsed": {str(k): bool(v) for k, v in collapsed.items()},
        "list": selected if isinstance(selected, str) else None,
        "language": language if language in LANGUAGES else "auto",
    }


def save(config_file, state):
    path = paths.state_path(config_file)
    try:
        paths.write_text_atomic(path, json.dumps(state, ensure_ascii=False, indent=2) + "\n")
    except OSError:
        return False  # a read-only folder must never break the UI
    return True


def backup_name(now):
    """MacroTab.backup-YYYYMMDD-HHMMSS.json for a datetime."""
    return "MacroTab.backup-" + now.strftime("%Y%m%d-%H%M%S") + ".json"


def reset_config(config_file, defaults_text, now):
    """Replace the config with the defaults, keeping the old file as a backup. Returns the backup path or None."""
    backup = None
    if os.path.exists(config_file):
        backup = os.path.join(os.path.dirname(config_file), backup_name(now))
        paths.write_text_atomic(backup, paths.read_text(config_file))
    paths.write_text_atomic(config_file, defaults_text)
    return backup
