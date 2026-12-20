"""Block kinds (what a block in MacroTab.json can be). Pure Python: no bpy import.

Each kind is described by KindSpec: its keys and a validate() that returns the cleaned block
plus a list of problem messages. Adding a new kind = add a spec here, a drawer in ui.py,
the schema entry, docs and tests (see AGENTS.md).
"""
import re
from typing import NamedTuple

ID_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
OPERATOR_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_]+$")
IDENT_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
ICON_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")

COMMON_KEYS = ("id", "type", "label", "description", "category", "enabled")
CONTEXTS = ("EXEC_DEFAULT", "INVOKE_DEFAULT")
SPACER_SIZES = ("small", "medium", "large")


class Problem(NamedTuple):
    level: str  # "error" (block dropped / file unusable) or "warning" (block kept)
    where: str  # block id or "file"
    message: str


class KindSpec(NamedTuple):
    name: str
    keys: tuple  # kind-specific keys
    validate: object  # callable(raw: dict, where: str) -> (extra: dict, problems: list)
    counts: bool  # does it count as a "feature" (False for splitter / spacer)


def _text_ok(value):
    """A text is a string or {"en": "...", "ja": "..."}."""
    if isinstance(value, str):
        return True
    return isinstance(value, dict) and bool(value) and all(isinstance(k, str) and isinstance(v, str) for k, v in value.items())


def _json_value_ok(value, depth=0):
    if depth > 4:
        return False
    if value is None or isinstance(value, (bool, int, float, str)):
        return True
    if isinstance(value, list):
        return all(_json_value_ok(v, depth + 1) for v in value)
    return False


def _validate_button(raw, where):
    problems = []
    extra = {}
    operator = raw.get("operator")
    script = raw.get("script")
    if operator is None and script is None:
        problems.append(Problem("error", where, 'a button needs "operator" (e.g. "uv.unwrap") or "script" (a .py file path)'))
        return extra, problems
    if operator is not None and script is not None:
        problems.append(Problem("error", where, 'write only one of "operator" and "script"'))
        return extra, problems
    if operator is not None:
        if not isinstance(operator, str) or not OPERATOR_RE.match(operator):
            problems.append(Problem("error", where, f'"operator" must look like "category.name" (got {operator!r})'))
            return extra, problems
        extra["operator"] = operator
    else:
        if not isinstance(script, str) or not script.strip():
            problems.append(Problem("error", where, '"script" must be a file path string'))
            return extra, problems
        extra["script"] = script
    args = raw.get("args", {})
    if not isinstance(args, dict) or not all(isinstance(k, str) and IDENT_RE.match(k) and _json_value_ok(v) for k, v in args.items()):
        problems.append(Problem("error", where, '"args" must be an object like {"margin": 0.01} (values: bool, number, text or a list of them)'))
        return extra, problems
    extra["args"] = args
    context = raw.get("context", "EXEC_DEFAULT")
    if context not in CONTEXTS:
        problems.append(Problem("error", where, f'"context" must be one of {", ".join(CONTEXTS)}'))
        return extra, problems
    extra["context"] = context
    icon = raw.get("icon")
    if icon is not None:
        if isinstance(icon, str) and ICON_RE.match(icon):
            extra["icon"] = icon
        else:
            problems.append(Problem("warning", where, '"icon" must be a Blender icon name such as "TRASH"; ignored'))
    confirm = raw.get("confirm")
    if confirm is not None:
        if _text_ok(confirm) and confirm != "":
            extra["confirm"] = confirm
        else:
            problems.append(Problem("warning", where, '"confirm" must be a text; ignored'))
    return extra, problems


def _validate_prop(raw, where):
    problems = []
    extra = {}
    path = raw.get("path")
    parts = path.split(".") if isinstance(path, str) else []
    if len(parts) < 2 or not all(IDENT_RE.match(p) for p in parts):
        problems.append(Problem("error", where, '"path" must be a data path such as "scene.render.film_transparent" (names joined by dots)'))
        return extra, problems
    extra["path"] = path
    for key in ("slider", "toggle", "expand"):
        if key in raw:
            if isinstance(raw[key], bool):
                extra[key] = raw[key]
            else:
                problems.append(Problem("warning", where, f'"{key}" must be true or false; ignored'))
    icon = raw.get("icon")
    if icon is not None:
        if isinstance(icon, str) and ICON_RE.match(icon):
            extra["icon"] = icon
        else:
            problems.append(Problem("warning", where, '"icon" must be a Blender icon name such as "SNAP_ON"; ignored'))
    return extra, problems


def _validate_splitter(raw, where):
    return {}, []


def _validate_spacer(raw, where):
    size = raw.get("size", "medium")
    if size not in SPACER_SIZES:
        return {"size": "medium"}, [Problem("warning", where, f'"size" must be one of {", ".join(SPACER_SIZES)}; using "medium"')]
    return {"size": size}, []


KINDS = {
    "button": KindSpec("button", ("operator", "script", "args", "context", "icon", "confirm"), _validate_button, True),
    "prop": KindSpec("prop", ("path", "slider", "toggle", "expand", "icon"), _validate_prop, True),
    "splitter": KindSpec("splitter", (), _validate_splitter, False),
    "spacer": KindSpec("spacer", ("size",), _validate_spacer, False),
}


def validate_common(raw, where):
    """Validate keys shared by every kind. Returns (common_dict, problems)."""
    problems = []
    common = {"label": None, "description": None, "category": None, "enabled": True}
    for key in ("label", "description"):
        if key in raw:
            if _text_ok(raw[key]):
                common[key] = raw[key]
            else:
                problems.append(Problem("warning", where, f'"{key}" must be a text or {{"en": "...", "ja": "..."}}; ignored'))
    if "category" in raw:
        category = raw["category"]
        if isinstance(category, str) and category.strip() and all(part.strip() for part in category.split("/")):
            common["category"] = "/".join(part.strip() for part in category.split("/"))
        else:
            problems.append(Problem("warning", where, '"category" must be a text such as "Rig" or "Rig/Constraints"; ignored'))
    if "enabled" in raw:
        if isinstance(raw["enabled"], bool):
            common["enabled"] = raw["enabled"]
        else:
            problems.append(Problem("warning", where, '"enabled" must be true or false; ignored'))
    return common, problems
