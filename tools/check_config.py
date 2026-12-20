"""Check a MacroTab.json without Blender.

    python tools/check_config.py                 # the default config shipped in the package
    python tools/check_config.py path\\to\\MacroTab.json

Prints every problem with the block it belongs to. Exit code 1 if there is an error
(warnings alone do not fail). Operator names are only checked for their shape here;
whether an operator exists in your Blender is shown in the panel.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from macro_tab import config, paths  # noqa: E402


def main(argv):
    target = argv[1] if len(argv) > 1 else os.path.join(ROOT, "macro_tab", "defaults", "MacroTab.json")
    try:
        text = paths.read_text(target)
    except OSError as exc:
        print(f"cannot read {target}: {exc}")
        return 1
    cfg = config.parse_text(text)
    for problem in cfg.problems:
        print(f"{problem.level.upper():7} {problem.where}: {problem.message}")
    errors = [p for p in cfg.problems if p.level == "error"]
    print(f"{target}: {len(cfg.items)} blocks ({config.count_features(cfg.items)} features), {len(cfg.lists)} lists, "
          f"{len(errors)} errors, {len(cfg.problems) - len(errors)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
