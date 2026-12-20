"""MacroTab.json: reading, checking, merging and laying out blocks. Pure Python: no bpy import.

File shape (see AI_GUIDE.md):
    { "items": [ {block}, ... ], "lists": [ {"id", "label", "items": [ids]} ] }
One feature = one block in "items". A broken block is dropped (with a reason) and the rest keeps working.
"""
from typing import NamedTuple

from . import jsonc
from .kinds import ID_RE, KINDS, Problem, validate_common

ALL_LIST_ID = "__all__"


class Config(NamedTuple):
    items: tuple  # normalized blocks (dicts), file order, duplicates/broken ones removed
    lists: tuple  # normalized lists (dicts)
    problems: tuple  # Problem tuples


def empty_config(problems=()):
    return Config((), (), tuple(problems))


def parse_text(text):
    """Parse the text of a config file into a Config. Never raises."""
    try:
        data = jsonc.loads(text)
    except ValueError as exc:
        return empty_config([Problem("error", "file", f"cannot read the file: {exc}")])
    return normalize(data)


def _is_legacy(data):
    """The pre-1.0 format was {"Category": [ {"name", "program"} ]} (exec strings)."""
    if "items" in data or "lists" in data:
        return False
    for value in data.values():
        if isinstance(value, list) and value and isinstance(value[0], dict) and "program" in value[0]:
            return True
        if isinstance(value, dict) and ("buttons" in value or "children" in value):
            return True
    return False


def normalize(data):
    problems = []
    if not isinstance(data, dict):
        return empty_config([Problem("error", "file", 'the top level must be an object like {"items": [...]}')])
    if _is_legacy(data):
        return empty_config([Problem(
            "error", "file",
            'this is the old format ("program" strings). Convert it with tools/migrate_legacy.py or use "Reset to defaults".')])
    for key in data:
        if key not in ("items", "lists", "$schema"):
            problems.append(Problem("warning", "file", f'unknown top-level key "{key}" ignored'))
    raw_items = data.get("items", [])
    if not isinstance(raw_items, list):
        return empty_config(problems + [Problem("error", "file", '"items" must be a list of blocks')])

    items = []
    seen = set()
    for index, raw in enumerate(raw_items):
        where = f"items[{index}]"
        block, block_problems = _normalize_block(raw, where, seen)
        problems.extend(block_problems)
        if block is not None:
            seen.add(block["id"])
            items.append(block)

    lists = []
    raw_lists = data.get("lists", [])
    if not isinstance(raw_lists, list):
        problems.append(Problem("error", "file", '"lists" must be a list; ignored'))
        raw_lists = []
    ids = {item["id"] for item in items}
    list_ids = set()
    for index, raw in enumerate(raw_lists):
        entry, entry_problems = _normalize_list(raw, f"lists[{index}]", ids, list_ids)
        problems.extend(entry_problems)
        if entry is not None:
            list_ids.add(entry["id"])
            lists.append(entry)
    return Config(tuple(items), tuple(lists), tuple(problems))


def _normalize_block(raw, where, seen):
    if not isinstance(raw, dict):
        return None, [Problem("error", where, "a block must be an object { ... }")]
    block_id = raw.get("id")
    if not isinstance(block_id, str) or not ID_RE.match(block_id):
        return None, [Problem("error", where, '"id" is required: letters, digits, "_", "-" or "." only')]
    where = block_id
    if block_id in seen:
        return None, [Problem("error", where, "this id is already used by another block; the later one is ignored")]
    kind_name = raw.get("type")
    spec = KINDS.get(kind_name)
    if spec is None:
        return None, [Problem("error", where, f'"type" must be one of {", ".join(KINDS)} (got {kind_name!r})')]

    problems = []
    common, common_problems = validate_common(raw, where)
    problems.extend(common_problems)
    extra, extra_problems = spec.validate(raw, where)
    problems.extend(extra_problems)
    if any(p.level == "error" for p in extra_problems):
        return None, problems
    known = {"id", "type", "label", "description", "category", "enabled", *spec.keys}
    for key in raw:
        if key not in known:
            problems.append(Problem("warning", where, f'unknown key "{key}" ignored'))
    block = {"id": block_id, "type": kind_name}
    block.update(common)
    block.update(extra)
    return block, problems


def _normalize_list(raw, where, item_ids, list_ids):
    if not isinstance(raw, dict):
        return None, [Problem("error", where, "a list must be an object { ... }")]
    list_id = raw.get("id")
    if not isinstance(list_id, str) or not ID_RE.match(list_id) or list_id == ALL_LIST_ID:
        return None, [Problem("error", where, '"id" is required for a list: letters, digits, "_", "-" or "."')]
    where = f"list {list_id}"
    if list_id in list_ids:
        return None, [Problem("error", where, "this id is already used by another list")]
    members = raw.get("items", [])
    if not isinstance(members, list) or not all(isinstance(m, str) for m in members):
        return None, [Problem("error", where, '"items" must be a list of block ids')]
    problems = []
    kept = []
    for member in members:
        if member in item_ids:
            kept.append(member)
        else:
            problems.append(Problem("warning", where, f'block id "{member}" was not found'))
    label = raw.get("label", list_id)
    if not isinstance(label, (str, dict)):
        label = list_id
    return {"id": list_id, "label": label, "items": kept}, problems


def select_items(config, list_id=None):
    """Blocks to show, in display order. Disabled blocks are removed.

    list_id None / "__all__" -> every block in file order; otherwise the ids listed in that list.
    An unknown list id falls back to "all".
    """
    enabled = [item for item in config.items if item["enabled"]]
    if list_id in (None, ALL_LIST_ID):
        return enabled
    for entry in config.lists:
        if entry["id"] == list_id:
            by_id = {item["id"]: item for item in enabled}
            return [by_id[i] for i in entry["items"] if i in by_id]
    return enabled


def resolve_text(value, locale, fallback=""):
    """Pick a text for the UI language. value: str, {"en": ..., "ja": ...} or None."""
    if value is None:
        return fallback
    if isinstance(value, str):
        return value
    short = (locale or "en").split("_")[0].lower()
    for key in (locale, short, "en"):
        if key in value:
            return value[key]
    return next(iter(value.values()), fallback)


class Group(NamedTuple):
    name: str  # one path segment of the category
    path: str  # full path "Rig/Constraints" (the key used for the collapsed state)
    children: list  # entries: block dict or Group


def build_tree(blocks):
    """Arrange blocks into groups by category path ("A/B" = group B inside group A).

    A group sits where its first block appeared; blocks without a category stay at the top level
    in file order. Returns a list of entries (block dict or Group).
    """
    root = []
    groups = {}

    def group_for(path):
        if path in groups:
            return groups[path]
        parts = path.split("/")
        parent_list = root if len(parts) == 1 else group_for("/".join(parts[:-1])).children
        group = Group(parts[-1], path, [])
        groups[path] = group
        parent_list.append(group)
        return group

    for block in blocks:
        category = block.get("category")
        if category:
            group_for(category).children.append(block)
        else:
            root.append(block)
    return root


def count_features(blocks):
    return sum(1 for b in blocks if KINDS[b["type"]].counts)
