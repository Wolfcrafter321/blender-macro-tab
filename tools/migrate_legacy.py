"""Convert an old MacroTab.json (v2: {"Category": [{"name", "program"}]}) to the block format.

    python tools/migrate_legacy.py OLD.json NEW.json

Known helper calls and plain bpy.ops.<category>.<name>(literal args) become button blocks.
Everything else is listed as skipped and is NOT carried over (arbitrary code is never run from the config now).
The old file is only read. NEW.json is refused if it already exists.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from macro_tab import config, jsonc, legacy, paths  # noqa: E402


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 2
    source, target = argv[1], argv[2]
    if os.path.exists(target):
        print(f"{target} already exists; choose another name (nothing was written)")
        return 1
    data = jsonc.loads(paths.read_text(source))
    new, notes = legacy.convert(data)
    for note in notes:
        print("skipped:", note)
    problems = [p for p in config.normalize(new).problems if p.level == "error"]
    if problems:
        print("the converted file has errors; nothing was written:", problems)
        return 1
    paths.write_text_atomic(target, json.dumps(new, ensure_ascii=False, indent=2) + "\n")
    print(f"wrote {target}: {len(new['items'])} blocks, {len(notes)} skipped")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
